"""Exercise independent direction drafts, save/cancel/reboot and actual output signs."""
from test_touch_calibration import fixture,run_test
extra=r'''
typedef struct {unsigned at,x,y;} Event;
static Event events[80];static unsigned n,next_at;
static unsigned direction_headers;
static void tap(unsigned x,unsigned y){events[n++]=(Event){next_at,x,y};next_at+=300;}
static void reset(void){n=0;next_at=100;direction_headers=0;motor_raises=motor_lowers=0;}
static void open_direction(void){tap(20,20);tap(60,140);tap(240,64);}
static bool point(uint16_t *x,uint16_t *y){
 for(unsigned i=0;i<n;++i)if(tick>=events[i].at&&tick<events[i].at+90){*x=events[i].x;*y=events[i].y;return true;}
 return false;
}
static bool pressed(void){uint16_t x,y;return point(&x,&y);}
static void label(const char *s){if(!strcmp(s,"DIRECTIONS")){++direction_headers;assert(!motor_output);}assert(strcmp(s,"ENCODER TEST"));}
static void run_ui(void){
 tick=ready_at=0;step=-1;ready_count=0;goal=2;boot_hold=menu_test=0;
 point_override=point;pressed_override=pressed;label_override=label;
 if(setjmp(stop)==0)hmi_main();
 assert(direction_headers&&ready_count==2&&!motor_output);
 point_override=NULL;pressed_override=NULL;label_override=NULL;
}
static void encoder_step(int expected){
 Encoder_Zero();encoder_counter=(uint16_t)(encoder_counter+4);++tick;Encoder_Tick1ms(tick);
 EncoderSnapshot e;Encoder_Read(&e);assert(e.counts==expected&&e.direction==(expected>0?1:-1));
}
int main(void){
 flash=mmap((void *)0x0800f000,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED,-1,0);
 assert(flash!=MAP_FAILED);flash+=2048;memset(flash,255,2048);
 uint16_t raw[3][2];TouchCalibration cal;
 for(unsigned i=0;i<3;++i)raw_for(0,target[i][0],target[i][1],raw[i]);
 assert(TouchCal_Build(&cal,raw,target));DeviceSettings s,loaded;Settings_Default(&s);
 assert(TouchCal_SaveSettings(&cal,&s));unsigned writes=programs;
 /* Both local BACK and parent Cancel discard flips, including runtime state. */
 reset();open_direction();tap(30,64);tap(240,64);tap(40,217);tap(40,217);tap(40,217);run_ui();
 assert(TouchCal_LoadSettings(&loaded)&&!loaded.motor_reversed&&!loaded.encoder_reversed&&programs==writes);encoder_step(4);
 reset();open_direction();tap(30,64);tap(240,64);tap(260,217);tap(40,217);tap(40,217);run_ui();
 assert(TouchCal_LoadSettings(&loaded)&&!loaded.motor_reversed&&!loaded.encoder_reversed&&programs==writes);
 /* Check all four combinations after Save and on a following reboot. */
 for(unsigned motor=0;motor<2;++motor)for(unsigned encoder=0;encoder<2;++encoder)
 for(unsigned nc=0;nc<2;++nc)for(unsigned swap=0;swap<2;++swap){
  assert(TouchCal_LoadSettings(&loaded));reset();open_direction();
  if(loaded.motor_reversed!=motor)tap(30,64);
  if(loaded.encoder_reversed!=encoder)tap(240,64);
  if(loaded.limits_swapped!=swap)tap(30,140);
  if(loaded.limits_nc!=nc)tap(240,140);
  physical_limits=nc?3:0;
  tap(260,217);tap(260,217);tap(260,50);run_ui();
  assert(TouchCal_LoadSettings(&loaded)&&loaded.motor_reversed==motor&&loaded.encoder_reversed==encoder&&loaded.limits_swapped==swap&&loaded.limits_nc==nc);
  assert(motor?motor_lowers>0&&motor_raises==0:motor_raises>0&&motor_lowers==0);encoder_step(encoder?-4:4);
  reset();open_direction();tap(40,217);tap(40,217);tap(40,217);tap(260,50);run_ui();
  assert(motor?motor_lowers>0&&motor_raises==0:motor_raises>0&&motor_lowers==0);encoder_step(encoder?-4:4);
 }
 puts("PASS: directions replace encoder entry, local/parent rollback, independent flips, all four saved/rebooted motor and encoder signs");
}
'''
if __name__=='__main__':run_test(fixture.replace('int main(void){','int calibration_suite_main(void){')+extra)
