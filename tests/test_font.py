"""Exhaustively verify lossless font expansion, original pixels and every input byte."""
from pathlib import Path
import hashlib,json,struct,subprocess,tempfile
root=Path(__file__).resolve().parents[1]
asset=json.loads((root/'assets/font11x23.json').read_text())
values=[row for glyph in asset['rows'] for row in glyph]
assert len(values)==95*23
# Original firmware's row digest: this optimization may not change any glyph pixel.
assert hashlib.sha256(','.join(map(str,values)).encode()).hexdigest()=='691c856adb4e71a5d500f386d1a66176adef9ed9dbe7f8892cff2b90f8e57393'
subprocess.run(['python3',str(root/'scripts/generate_font.py'),'--check'],check=True)
with tempfile.TemporaryDirectory() as tmp:
 source=Path(tmp)/'font_test.c'
 source.write_text('''
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "fonts.h"
int main(void){
 assert(sizeof(font11x23)==4370);Font_Init();
 for(unsigned c=0;c<256;++c){unsigned expected=c>=32&&c<=126?c-32:'?'-32;assert(Font_Glyph((uint8_t)c)==font11x23[expected]);}
 for(unsigned row=0;row<CHARHEIGHT;++row)assert(Font_Glyph(' ')[row]==0);
 uint16_t copy[FONT_GLYPH_COUNT][CHARHEIGHT];memcpy(copy,font11x23,sizeof copy);
 Font_Init();assert(!memcmp(copy,font11x23,sizeof copy));
 assert(fwrite(font11x23,1,sizeof font11x23,stdout)==sizeof font11x23);
}
''')
 exe=Path(tmp)/'font_test'
 subprocess.run(['gcc','-std=c11','-Wall','-Wextra','-Werror','-fsanitize=undefined,bounds','-I'+str(root/'Core/Inc'),str(source),str(root/'Core/Src/fonts.c'),'-o',str(exe)],check=True)
 assert subprocess.check_output([str(exe)])==struct.pack('<2185H',*values)
assert 'Font_Init();' in (root/'Core/Src/ILI9341_driver.c').read_text()
print('PASS: all2185 original glyph rows decoded bit-exactly, stable lookup pointers for all256 bytes, idempotent initialization, undefined/bounds checks')
