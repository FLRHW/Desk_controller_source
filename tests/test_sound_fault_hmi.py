"""Real Lower-at-Min -> Invalid tone -> sound current fault -> retained diagnostic UI."""
from test_touch_calibration import fixture,run_test
from test_motor_sound import sound_mock
from test_sound_hmi import extra
helpers=extra[:extra.index('int main(void){')]
main=r'''
static unsigned source_rows,last_rows,current_rows;static bool fault_page;
static void glyph(unsigned x,unsigned y,const char*s){
 if(x==8&&y==2)fault_page=!strcmp(s,"FAULT / RESET");
 if(!fault_page)return;
 if(x==107&&y==54){assert(!strcmp(s,"SND INVALID N1"));++source_rows;}
 if(x==8&&y==54&&!strcmp(s,"Last:"))++last_rows;
 if(x==85&&y==106){assert(!strcmp(s,"1.80 / 1.20 A"));++current_rows;}
}
int main(void){
 flash=mmap((void*)0x0800f000,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED,-1,0);assert(flash!=MAP_FAILED);flash+=2048;memset(flash,255,2048);
 uint16_t raw[3][2];TouchCalibration cal;for(unsigned i=0;i<3;++i)raw_for(0,target[i][0],target[i][1],raw[i]);assert(TouchCal_Build(&cal,raw,target));
 DeviceSettings cfg,saved;Settings_Default(&cfg);assert(Settings_Set(&cfg,SET_ENCODER_SCALE,10000));
 cfg.min_cm=74;cfg.max_cm=120;cfg.memory_cm[0]=75;cfg.memory_cm[1]=100;cfg.memory_cm[2]=110;
 cfg.raise_current_da=cfg.lower_current_da=12;cfg.height_saved=1;cfg.saved_height_centi_cm=7400;cfg.saver_seconds=0;
 assert(TouchCal_SaveSettings(&cal,&cfg));reset(3200);adc_mode=6;motor_runs=0;
 tap(275,190);next_at=900;tap(275,190);next_at=1700;tap(275,190);run();
 assert(!Motor_GetFault()&&status().completed[0]==3&&status().requested[0]==3&&!motor_runs);
 /* Reproduce original report at an explicitly selected1.2-A sound threshold. */
 cfg.sound_current_da=12;assert(TouchCal_SaveSettings(&cal,&cfg));reset(6500);adc_mode=6;
 tap(275,190);next_at=900;tap(20,20);tap(60,140);tap(150,217);tap(240,140);tap(240,64);
 for(unsigned i=0;i<37;++i)events[n++]=(Event){2400+i*90,160,150};
 run();assert(!Motor_GetFault()&&source_rows>=2&&last_rows&&current_rows>=2&&!motor_runs);
 /* Sound limit is an ordinary numeric setting; Sounds tile remains a toggle. */
 assert(TouchCal_SaveSettings(&cal,&cfg));reset(4000);
 tap(20,20);tap(60,140);tap(60,140);tap(60,140);key(7);key(1);key(14);key(13);key(11);tap(260,217);run();
 assert(TouchCal_LoadSettings(&saved)&&saved.sound_current_da==20&&saved.raise_current_da==12&&saved.lower_current_da==12);
 puts("PASS: repeated bound presses with independent limit, sound-fault source/mean UI, retained after held Reset and editable sound-only setting");
}
'''
if __name__=='__main__':
 source=fixture.replace('int main(void){','int calibration_suite_main(void){')
 source=source.replace('void ILI9341_DrawStringNoDMA(', 'static void glyph(unsigned,unsigned,const char*);\nvoid ILI9341_DrawStringNoDMA(').replace('    if(label_override)label_override(s);','    glyph(x,y,s);if(label_override)label_override(s);')
 source=source.replace('static uint8_t *flash;', 'static bool wave;\nstatic uint8_t *flash;')
 source=source.replace('static bool motor_output;','static bool wave;static unsigned wave_result;\nstatic bool motor_output;')
 source=source.replace('void MotorIO_Off(void){','void MotorIO_Off(void){wave=false;if(wave_result==0)wave_result=3;')
 source=source.replace('void HAL_Delay(uint32_t ms){','static unsigned end_at;static bool simulate;\nvoid HAL_Delay(uint32_t ms){')
 source=source.replace('    assert(tick<120000);','    if(end_at&&tick>=end_at)longjmp(stop,1);\n    assert(tick<120000);')
 source=source.replace('    assert(!locked && addr>=','    assert(!wave);\n    assert(!locked && addr>=')
 backend=sound_mock.replace('static bool wave,','static bool ').replace('wave_result=3;','wave_result;').replace('adc_mode==4&&adc_tag?2800:0','adc_mode==6&&adc_tag?900:adc_mode==4&&adc_tag?2800:0')
 backend=backend.replace('static bool prepare_sound(void){++prepare_count;assert(!wave&&!motor_output);return can_prepare;}','').replace(',can_prepare=true','').replace('restore_count,prepare_count,starts','restore_count,starts')
 helpers=helpers.replace(',end_at;', ';').replace('static bool simulate;','')
 run_test(source+backend+helpers+main, diagnostics=True)
