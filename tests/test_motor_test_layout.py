"""Actual diagnostic rendering: roles, row/column layout and redraw isolation."""
from test_touch_calibration import fixture, run_test
extra = r'''
typedef struct {unsigned from,to,x,y;} Contact;
static const Contact contacts[]={
 {100,190,20,20},{400,490,60,140},{700,790,150,217},
 {1000,1090,240,140},{1300,1390,30,90},
 {2200,2600,240,155},{3000,3400,60,155},{3700,3790,40,217},
 {4000,4090,40,217},{4300,4390,40,217},{4600,4690,40,217}
};
static bool view;
static uint16_t expected_text,expected_value;
static unsigned header,labels_mask,a_bits,b_bits,states,pwm_values,erases;
static bool point(uint16_t*x,uint16_t*y){for(unsigned i=0;i<sizeof contacts/sizeof contacts[0];++i)if(tick>=contacts[i].from&&tick<contacts[i].to){*x=contacts[i].x;*y=contacts[i].y;return true;}return false;}
static bool pressed(void){uint16_t x,y;return point(&x,&y);}
static void inspect(uint16_t x,uint16_t y,const char*s,uint16_t c){
 if(y==2&&!strcmp(s,"MOTOR TEST")){view=true;assert(x==8&&c==expected_text);}
 if(y==2&&!strcmp(s,"DIAGNOSTICS"))view=false;
 if(!view)return;
 assert(!strstr(s,"X4")&&!strstr(s,"A:")&&!strstr(s,"B:")&&!strstr(s,"ENC/HEIGHT"));
 if(!strcmp(s,"HEIGHT LIMITS OFF")){assert(x==125&&y==2&&c==expected_value);++header;}
 const char *names[]={"A","B","ENC"};
 for(unsigned i=0;i<3;++i)if(!strcmp(s,names[i])){assert(x==231&&y==28+i*25&&c==expected_text);labels_mask|=1U<<i;}
 if(x==275&&(y==28||y==53)){assert(strlen(s)==1&&(s[0]=='0'||s[0]=='1')&&c==expected_value);if(y==28)a_bits|=1U<<(s[0]-'0');else b_bits|=1U<<(s[0]-'0');}
 if(x==275&&y==78){assert(c==expected_value&&(!strcmp(s,"IDLE")||!strcmp(s,"POS")||!strcmp(s,"NEG")));++states;}
 if(x==110&&(y==28||y==53||y==78)){assert(x+strlen(s)*11<=220);assert(c==expected_value||c==RED);}
 if(!strcmp(s,"PWM"))assert(x==14&&y==103&&c==expected_text);
 if(x==110&&y==103){assert(c==expected_value&&x+strlen(s)*11<=308);++pwm_values;}
}
static void inspect_clear(unsigned x,unsigned y,unsigned w,unsigned h){
 if(!view)return;
 /* Dynamic readout erasure must never touch title/warning or A/B/ENC labels. */
 if(y<25)assert(x+w<=8||x>=312||y+h<=2);
 if((y==28||y==53||y==78)&&x>=110){assert(x+w<=231||x>=275);++erases;}
}
int main(void){
 flash=mmap((void*)0x0800f000,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED,-1,0);assert(flash!=MAP_FAILED);flash+=2048;
 uint16_t raw[3][2];TouchCalibration cal;for(unsigned i=0;i<3;++i)raw_for(0,target[i][0],target[i][1],raw[i]);assert(TouchCal_Build(&cal,raw,target));
 for(unsigned light=0;light<2;++light){
  memset(flash,255,2048);DeviceSettings cfg;Settings_Default(&cfg);cfg.counts_configured=1;cfg.counts_per_cm_centi=40000;
  cfg.text_colour_index=light?8:11;cfg.value_colour_index=3;cfg.highlight_colour_index=1;cfg.light_mode=light;
  cfg.raise_pct=25;cfg.lower_pct=75;cfg.raise_current_da=cfg.lower_current_da=50;
  cfg.saved_height_centi_cm=9000;cfg.height_saved=1;cfg.sound_muted=1;assert(TouchCal_SaveSettings(&cal,&cfg));
  expected_text=Settings_ThemeColour(&cfg,THEME_TEXT);expected_value=Settings_ThemeColour(&cfg,THEME_VALUES);assert(expected_text!=expected_value);
  tick=ready_at=0;step=-1;ready_count=0;goal=999;boot_hold=menu_test=0;view=false;
  header=labels_mask=a_bits=b_bits=states=pwm_values=erases=0;
  point_override=point;pressed_override=pressed;layout_draw=inspect;layout_clear=inspect_clear;
  if(setjmp(stop)==0)hmi_main();
  assert(!motor_output&&!Motor_GetFault()&&header==1&&labels_mask==7&&a_bits==3&&b_bits==3&&states>2&&pwm_values>3&&erases>10);
 }
 puts("PASS: diagnostic A/B/ENC roles, no X4/colons, aligned PWM, bounded values, isolated redraws, both themes");
}
'''
if __name__ == '__main__':
    source = fixture.replace('int main(void){', 'int calibration_suite_main(void){')
    source = source.replace('for(uint32_t i=0;i<ms;++i){++tick;', 'for(uint32_t i=0;i<ms;++i){encoder_ab=(tick/30)%4;if(motor_output)encoder_counter+=(motor_direction==MOTOR_RAISE?1:-1);++tick;')
    source = source.replace('    assert(tick<120000);', '    if(tick>=5000)longjmp(stop,1);\n    assert(tick<120000);')
    source = source.replace('void ILI9341_DrawStringNoDMA(', 'static void (*layout_draw)(uint16_t,uint16_t,const char*,uint16_t);\nvoid ILI9341_DrawStringNoDMA(')
    source = source.replace('    if(label_override)label_override(s);', '    if(layout_draw)layout_draw(x,y,s,c);\n    if(label_override)label_override(s);')
    source = source.replace('void ILI9341_FillRect(', 'static void (*layout_clear)(unsigned,unsigned,unsigned,unsigned);\nvoid ILI9341_FillRect(')
    source = source.replace('    assert(x+w<=320 && y+h<=240);', '    assert(x+w<=320 && y+h<=240);if(layout_clear)layout_clear(x,y,w,h);')
    run_test(source + extra)
