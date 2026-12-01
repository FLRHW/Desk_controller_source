"""Adjust all out-of-travel limits/presets, Continue, verify and Save the timed calibration."""
from test_timed_hmi import extra,run_case
extra=extra.replace('static unsigned endpoint_release_at;', 'static unsigned endpoint_release_at,adjust_page;static bool saw_continue,saw_save;')
extra=extra.replace(' if(x!=8||y!=2)return;', ''' if(!strcmp(s,"CONTINUE"))saw_continue=true;
 if(!strcmp(s,"SAVE")&& !strcmp(page,"REVIEW CALIBRATION"))saw_save=true;
 if(x!=8||y!=2)return;''')
extra=extra.replace(' strcpy(page,s);page_at=tick;', ''' if(strcmp(page,s)||!strcmp(s,"CALIBRATION ADJUST"))page_at=tick;
 strcpy(page,s);if(!strcmp(s,"CALIBRATION ADJUST"))++adjust_page;''')
extra=extra.replace(' if(age>=190)return false;', '''
 if(!strcmp(page,"CALIBRATION ADJUST")){
  if(age>=190)return false;
  *x=30;*y=64;
  if(adjust_page==2)*y=140;
  if(adjust_page==3||adjust_page==6){*x=150;*y=217;}
  if(adjust_page==5)*y=140;
  if(adjust_page==8){*x=260;*y=217;}
  return true;
 }
 const char *digits=NULL;
 if(!strcmp(page,"LOW HEIGHT")||!strcmp(page,"MIN HEIGHT"))digits="70";
 if(!strcmp(page,"HIGH HEIGHT")||!strcmp(page,"MAX HEIGHT"))digits="80";
 if(!strcmp(page,"M1 HEIGHT"))digits="72";
 if(!strcmp(page,"M2 HEIGHT"))digits="76";
 if(!strcmp(page,"M3 HEIGHT"))digits="78";
 if(digits){
  unsigned phase=(age-100)/300;if(phase>3||(age-100)%300>=90)return false;
  unsigned key=phase==0?7:phase==3?11:digits[phase-1]=='0'?13:(digits[phase-1]-'1')/3*4+(digits[phase-1]-'1')%3;
  *x=43+key%4*78;*y=95+key/4*39;return true;
 }
 if(age>=190)return false;''')
extra=extra.replace('if(!strcmp(page,"TIMED PROFILE")||', 'if(!strcmp(page,"CHECK HEIGHT LIMITS")||!strcmp(page,"TIMED PROFILE")||')
extra=extra.replace('cfg.min_cm=70;cfg.max_cm=80;', 'cfg.min_cm=60;cfg.max_cm=90;')
extra=extra.replace('cfg.memory_cm[0]=72;cfg.memory_cm[1]=75;cfg.memory_cm[2]=78;', 'cfg.memory_cm[0]=65;cfg.memory_cm[1]=75;cfg.memory_cm[2]=85;')
extra=extra.replace('assert(saved.timed.mode&&', 'assert(saw_continue&&saw_save&&adjust_page==8&&saved.min_cm==70&&saved.max_cm==80&&saved.memory_cm[0]==72&&saved.memory_cm[1]==76&&saved.memory_cm[2]==78);\n assert(saved.timed.mode&&')
# This regression tests the complete save route; interruption is covered by the base suite.
extra=extra[:extra.index(' /* An interrupted measurement')]+' puts("PASS: timed physical-bound adjustment, Continue, verification and explicit Save persist all limits and presets");\n}\n'
if __name__=='__main__':run_case(extra)
