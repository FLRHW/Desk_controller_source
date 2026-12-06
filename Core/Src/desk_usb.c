#include "desk_usb.h"
#include "main.h"
#include "motor_control.h"
#include "motor_io.h"
#include "encoder.h"
#include <string.h>
#include <stddef.h>


#define LEASE_MS 300U
static volatile bool linked,abort_rx,stop_rx;
static uint8_t partial[16],used;
static volatile uint8_t queue[16];
static volatile bool queued;
typedef struct __attribute__((packed,aligned(4))) {
    uint8_t magic[2],version,opcode;
    uint16_t sequence;
    uint8_t result,flags;
    uint32_t uptime;
    int32_t height;
    uint32_t current;
    int64_t counts;
    uint8_t state,fault,direction,duty,limits,current_state;
    uint16_t session,min_cm,max_cm,memory[3];
    uint8_t mode,calibration;
    uint32_t field_value;
    uint8_t point,note,event,detail_flags;
    uint16_t trip_ma,limit_ma,elapsed;
    uint8_t field,checksum;
} Response;
_Static_assert(sizeof(Response)==64,"DT v1 reply layout");
_Static_assert(offsetof(Response,counts)==20 && offsetof(Response,state)==28 &&
    offsetof(Response,session)==34 && offsetof(Response,mode)==46 &&
    offsetof(Response,field_value)==48 && offsetof(Response,checksum)==63,"DT v1 offsets");
_Static_assert(SET_RAISE_CURRENT==0 && SET_MIN==3 && SET_M1==7 &&
    SET_RAISE_I1==15 && SET_SOUND_CURRENT==23 && SET_SOUND_DUTY==24 && SET_COUNT==25,"DT v1 field IDs");
static Response response;
#define reply ((uint8_t *)&response)
static bool pending,sent,owned,resetting;
static uint16_t token,generation,next_sequence;
static uint32_t renewed,reset_at;
static MotorDirection jog;

static uint32_t get32(const uint8_t *p)
{ return (uint32_t)p[0]|(uint32_t)p[1]<<8|(uint32_t)p[2]<<16|(uint32_t)p[3]<<24; }
static uint8_t crc(const uint8_t *p,unsigned n)
{
    uint8_t c=0;
    while(n--){c^=*p++;for(unsigned i=0;i<8;++i)c=(c<<1)^((c&128)?7:0);}
    return c;
}
static void release(void)
{
    if(owned)Motor_UserStop();
    owned=resetting=false;jog=MOTOR_STOP;token=0;
}
void DeskUSB_Link(bool dtr)
{
    linked=dtr;abort_rx=true;used=0;queued=false;
}
void DeskUSB_Receive(const uint8_t *p,unsigned count)
{
    if(!linked)return;
    while(count--){
        partial[used++]=*p++;
        if(used<16)continue;
        if(partial[0]=='T' && partial[1]=='D' && partial[2]==1 && partial[14]==0 && crc(partial,15)==partial[15]){
            if(partial[3]==DESK_STOP){stop_rx=true;abort_rx=true;queued=false;}
            if(!queued){
                for(unsigned i=0;i<16;++i)queue[i]=partial[i];
                queued=true;
            } else {abort_rx=true;queued=false;}
            used=0;
        } else {
            for(unsigned i=0;i<15;++i)partial[i]=partial[i+1];
            used=15;
        }
    }
}
bool DeskUSB_Active(void){return owned;}
bool DeskUSB_Connected(void){return linked;}

static void status(const DeviceSettings *s,bool home,uint8_t op,uint16_t seq,unsigned result,unsigned field)
{
    response.magic[0]='D';response.magic[1]='T';response.version=1;response.opcode=op|128;
    response.sequence=seq;response.result=result;
    int32_t height;bool known=Motor_GetHeight(&height);
    response.flags=home|(owned<<1)|(known<<2)|(s->timed.mode<<3)|(s->timed.uncertain<<4)|
             (s->height_dirty<<5)|((s->timed.status==1)<<6)|(MotorSound_Busy()<<7);
    response.uptime=HAL_GetTick();response.height=known?height:INT32_MIN;
    MotorCurrent current;Motor_ReadCurrent(&current);
    response.current=current.state==MOTOR_CURRENT_VALID?current.milliamps:UINT32_MAX;
    EncoderSnapshot encoder;Encoder_Read(&encoder);response.counts=encoder.counts;
    MotorStatus motor;Motor_ReadStatus(&motor);
    response.state=motor.state;response.fault=motor.fault;response.direction=motor.direction;response.duty=motor.duty_percent;
    response.limits=Motor_Limits();response.current_state=current.state;response.session=token;
    response.min_cm=s->min_cm;response.max_cm=s->max_cm;
    memcpy(response.memory,s->memory_cm,sizeof response.memory);
    response.mode=s->timed.mode;response.calibration=s->timed.status;
    response.field_value=field<SET_COUNT?Settings_Get(s,(SettingField)field):0;
    MotorFaultDetail detail;Motor_ReadFaultDetail(&detail);
    response.point=detail.point;response.note=detail.sound_note;response.event=detail.sound_event;
    response.detail_flags=detail.clipped|(detail.current_valid<<1);response.trip_ma=detail.milliamps;
    response.limit_ma=detail.limit_milliamps;response.elapsed=detail.elapsed_ms>65535?65535:detail.elapsed_ms;
    response.field=field;response.checksum=crc(reply,63);pending=true;sent=false;
}
void DeskUSB_Poll(bool home,bool touched,const DeviceSettings *s,bool (*prepare)(void))
{
    /* Retire only after data AND ZLP completion, before inspecting the mailbox.
       A host may have sent its next request since the previous foreground poll. */
    if(pending && sent && DeskUSB_TxIdle())pending=false;
    uint32_t now=HAL_GetTick();
    uint8_t command[16];bool have=false,stop;
    uint32_t key=MotorIO_Lock();
    bool abort=abort_rx;abort_rx=false;stop=stop_rx;stop_rx=false;
    if(!pending && queued){
        for(unsigned i=0;i<16;++i)command[i]=queue[i];
        queued=false;have=true;
    }
    MotorIO_Unlock(key);
    if(abort || !home || touched || !linked || (owned&&(uint32_t)(now-renewed)>=LEASE_MS))release();
    if(stop){Motor_UserStop();release();}
    if(owned && Motor_GetFault())jog=MOTOR_STOP;
    if(owned && !resetting){
        Motor_Service();
        if(jog)Motor_Request(jog,jog==MOTOR_RAISE?s->raise_pct:s->lower_pct);
        if(Motor_TakeTargetReached())MotorSound_Notify(MOTOR_SOUND_TARGET);
    }
    if(have){
        unsigned op=command[3],result=DESK_OK,field=255;
        uint16_t seq=command[4]|command[5]<<8;
        uint32_t arg=get32(command+6),session=get32(command+10);
        if(op==DESK_STATUS) {if(arg||session)result=DESK_BAD_COMMAND;}
        else if(op==DESK_FIELD){field=arg;if(arg>=SET_COUNT||session)result=DESK_RANGE;}
        else if(op==DESK_ACQUIRE){
            MotorStatus m;Motor_ReadStatus(&m);
            if(arg||session)result=DESK_BAD_COMMAND;
            else if(!home||touched||!linked||abort||owned||m.direction||m.duty_percent||MotorSound_Busy())result=DESK_BUSY;
            else {if(!++generation)++generation;token=generation;owned=true;next_sequence=seq+1;renewed=now;}
        } else if(op==DESK_STOP){Motor_UserStop();release();}
        else if(!owned||session!=token)result=DESK_SESSION;
        else if(seq!=next_sequence)result=DESK_SEQUENCE;
        else {
            ++next_sequence;
            if(op!=DESK_RESET)resetting=false;
            if(op==DESK_KEEPALIVE){if(arg)result=DESK_BAD_COMMAND;else renewed=now;}
            else if(op==DESK_RESET){
                if(arg||jog||Motor_MovingTo())result=DESK_BUSY;
                else {
                    renewed=now;
                    if(!resetting){resetting=true;reset_at=now;}
                    result=DESK_RESET_WAIT;
                    if((uint32_t)(now-reset_at)>=3000U){result=Motor_ResetFault()?DESK_OK:DESK_NOT_READY;release();}
                }
            } else if(op==DESK_JOG||op==DESK_PRESET||op==DESK_TARGET){
                unsigned cm=op==DESK_PRESET&&arg<3?s->memory_cm[arg]:arg;
                int32_t height;
                if(jog||Motor_MovingTo()||Motor_GetState()!=MOTOR_STOPPED)result=DESK_BUSY;
                else if((op==DESK_JOG&&(arg<1||arg>2))||(op==DESK_PRESET&&arg>=3)||cm>180)result=DESK_RANGE;
                else if(Motor_GetFault() || (op!=DESK_JOG && Motor_MoveError(cm)))result=DESK_NOT_READY;
                else if(op==DESK_JOG && Motor_GetHeight(&height) &&
                    ((arg==MOTOR_RAISE&&height>=s->max_cm*100)||(arg==MOTOR_LOWER&&height<=s->min_cm*100)))result=DESK_RANGE;
                else if(!prepare())result=DESK_SAVE_FAILED;
                else if(!linked||abort_rx||touched||(uint32_t)(HAL_GetTick()-now)>=LEASE_MS)result=DESK_SESSION;
                else {
                    renewed=HAL_GetTick();Motor_Service();
                    if(op==DESK_JOG){jog=(MotorDirection)arg;Motor_Request(jog,jog==MOTOR_RAISE?s->raise_pct:s->lower_pct);}
                    else if(!Motor_MoveTo(cm))result=DESK_NOT_READY;
                }
            } else result=DESK_BAD_COMMAND;
        }
        if(op>=DESK_JOG && op<=DESK_TARGET && (result==DESK_RANGE || result==DESK_NOT_READY))
            MotorSound_Notify(MOTOR_SOUND_INVALID);
        status(s,home&&!touched,op,seq,result,field);
    }
    /* A reply buffer is immutable until the actual CDC completion, including ZLP. */
    if(pending){
        if(!sent && linked && DeskUSB_Transmit(reply,sizeof response))sent=true;
        else if(!linked && !sent)pending=false;
    }
}
