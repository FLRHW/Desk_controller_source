"""Real Diagnostics/Fault reset: held acknowledgement, refusal and contact consumption."""
from test_touch_calibration import fixture,run_test
extra=r'''
typedef struct {unsigned from,to,x,y;bool valid;} Contact;
static Contact contacts[30];static unsigned count,menu_resets,cleared_at,blocked_labels;
static bool in_fault_menu,keep_clipped;static bool initial_clipped;
static unsigned highlights,normal_borders,snapshot_rows,last_rows;
static void contact(unsigned a,unsigned b,unsigned x,unsigned y,bool valid){contacts[count++]=(Contact){a,b,x,y,valid};}
static void tap(unsigned at,unsigned x,unsigned y){contact(at,at+90,x,y,true);}
static bool point(uint16_t*x,uint16_t*y){for(unsigned i=0;i<count;++i)if(tick>=contacts[i].from&&tick<contacts[i].to){*x=contacts[i].x;*y=contacts[i].y;return contacts[i].valid;}return false;}
static bool pressed(void){for(unsigned i=0;i<count;++i)if(tick>=contacts[i].from&&tick<contacts[i].to)return true;return false;}
static void rect(uint16_t x,uint16_t y,uint16_t w,uint16_t h,uint16_t c){
 if(in_fault_menu&&x==4&&y==134&&w==312&&h==56){
  if(c==Settings_Colour(4))++highlights;else ++normal_borders;
 }
}
static void glyph(uint16_t x,uint16_t y,const char*s){
 if(x==8&&y==2)in_fault_menu=!strcmp(s,"FAULT / RESET");
 if(!in_fault_menu)return;
 if(x==107&&y==54&&!strcmp(s,"RAISE P3"))++snapshot_rows;
 if(x==8&&y==54&&!strcmp(s,"Last:"))++last_rows;
 if(x==85&&y==106){assert(!strcmp(s,initial_clipped?"ADC CLIP / 0.10 A":"2.00 / 0.10 A"));assert(x+strlen(s)*11<=320);}
 if(!strcmp(s,"RESET - HOLD 3s")){++menu_resets;assert(!motor_output);}
 if(!strcmp(s,"RESET BLOCKED"))++blocked_labels;
 if(y==28&&!strcmp(s,"NO MOTOR FAULT")&&Touch_IsPressed())cleared_at=tick;
}
static void open(void){count=menu_resets=cleared_at=blocked_labels=0;in_fault_menu=false;highlights=normal_borders=snapshot_rows=last_rows=0;
 contact(100,500,275,45,true);tap(800,20,20);tap(1100,60,140);tap(1400,150,217);tap(1700,240,140);tap(2000,240,64);
}
static void run(unsigned end){tick=ready_at=0;step=-1;ready_count=0;goal=100;boot_hold=menu_test=0;
 fault_menu_end=end;motor_runs=0;current_adc_ok=true;current_adc_clipped=initial_clipped;current_adc_raw=1000;
 point_override=point;pressed_override=pressed;
 if(setjmp(stop)==0)hmi_main();
 assert(!motor_output&&menu_resets);fault_menu_end=0;
}
int main(void){
 flash=mmap((void*)0x0800f000,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED,-1,0);assert(flash!=MAP_FAILED);flash+=2048;memset(flash,255,2048);
 uint16_t raw[3][2];TouchCalibration cal;for(unsigned i=0;i<3;++i)raw_for(0,target[i][0],target[i][1],raw[i]);assert(TouchCal_Build(&cal,raw,target));
 DeviceSettings cfg;Settings_Default(&cfg);assert(TouchCal_SaveSettings(&cal,&cfg));
 /* Successful held menu reset hides before release and cannot resume the old command. */
 open();contact(2300,5600,160,140,true);contact(5600,5900,275,45,true);tap(6200,40,217);tap(6500,260,217);run(6800);
 assert(!Motor_GetFault()&&motor_runs==1&&cleared_at>=5300&&cleared_at<5600);
 assert(highlights==1&&snapshot_rows>=2&&last_rows>=1);
 /* A genuinely later fresh home press is the only second run. */
 open();contact(2300,5600,160,140,true);tap(6000,40,217);tap(6300,260,217);contact(6800,7200,275,45,true);run(7500);
 assert(!Motor_GetFault()&&motor_runs==2);
 /* Short / interrupted holds do not accumulate. */
 open();contact(2300,5100,160,140,true);run(5400);assert(Motor_GetFault()==MOTOR_FAULT_CURRENT&&motor_runs==1&&!cleared_at);assert(highlights==1&&normal_borders>=2);
 open();contact(2300,4000,160,140,true);contact(4100,5900,160,140,true);run(6200);assert(Motor_GetFault()==MOTOR_FAULT_CURRENT&&!cleared_at);
 /* Invalid coordinates and leaving the button restart the 3-second timer. */
 open();contact(2300,3900,160,140,true);contact(3900,4000,160,140,false);contact(4000,5700,160,140,true);run(6000);assert(Motor_GetFault()==MOTOR_FAULT_CURRENT&&!cleared_at);
 open();contact(2300,3900,160,140,true);contact(3900,4000,160,80,true);contact(4000,5700,160,140,true);run(6000);assert(Motor_GetFault()==MOTOR_FAULT_CURRENT&&!cleared_at);
 /* Persistent bad sensing refuses reset and keeps the button available. */
 keep_clipped=true;open();contact(2300,5600,160,140,true);run(6000);assert(Motor_GetFault()==MOTOR_FAULT_CURRENT&&blocked_labels&&menu_resets>=2&&!cleared_at);keep_clipped=false;
 initial_clipped=true;open();contact(2300,5600,160,140,true);run(6000);
 assert(!Motor_GetFault()&&highlights==1&&snapshot_rows>=2&&last_rows>=1);initial_clipped=false;
 puts("PASS: menu overcurrent reset, 3-second hold/refusal, immediate button removal, interrupted/invalid/drag holds and release/fresh-command gating");
}
'''
if __name__=='__main__':
 source=fixture.replace('int main(void){','int calibration_suite_main(void){')
 source=source.replace('void ILI9341_DrawRect(', 'static void rect(uint16_t,uint16_t,uint16_t,uint16_t,uint16_t);\nvoid ILI9341_DrawRect(')
 source=source.replace('assert(x+w<=320 && y+h<=240);}', 'assert(x+w<=320 && y+h<=240);rect(x,y,w,h,c);}')
 source=source.replace('void ILI9341_DrawStringNoDMA(', 'static void glyph(uint16_t,uint16_t,const char*);\nvoid ILI9341_DrawStringNoDMA(')
 source=source.replace('    if(label_override)label_override(s);','    glyph(x,y,s);\n    if(label_override)label_override(s);')
 source=source.replace('void HAL_Delay(uint32_t ms){','static unsigned fault_menu_end;\nstatic bool keep_clipped;\nvoid HAL_Delay(uint32_t ms){')
 source=source.replace('    assert(tick<120000);','    if(tick>600){current_adc_raw=0;current_adc_clipped=keep_clipped;}\n    if(fault_menu_end&&tick>=fault_menu_end)longjmp(stop,1);\n    assert(tick<120000);')
 extra=extra.replace('static bool in_fault_menu,keep_clipped;','static bool in_fault_menu;')
 run_test(source+extra)
