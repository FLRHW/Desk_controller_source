"""Verify the retained bitmaps and the lookup contract against every byte."""
from pathlib import Path
import hashlib
import re
import subprocess
import tempfile

root = Path(__file__).resolve().parents[1]
font = root / 'Core/Src/fonts.c'
values = re.findall(r'0x[0-9a-fA-F]+', font.read_text())
assert len(values) == 95 * 23
# Digest of the original firmware's glyph rows 32..126, in order.
assert hashlib.sha256(','.join(str(int(v, 16)) for v in values).encode()).hexdigest() == '691c856adb4e71a5d500f386d1a66176adef9ed9dbe7f8892cff2b90f8e57393'
with tempfile.TemporaryDirectory() as tmp:
    source = Path(tmp) / 'font_test.c'
    source.write_text('''
#include <assert.h>
#include "fonts.h"
int main(void) {
    assert(sizeof(font11x23) == 4370);
    for (unsigned c = 0; c < 256; ++c) {
        unsigned expected = c >= 32 && c <= 126 ? c - 32 : '?' - 32;
        assert(Font_Glyph((uint8_t)c) == font11x23[expected]);
    }
    for (unsigned row = 0; row < CHARHEIGHT; ++row)
        assert(Font_Glyph(' ')[row] == 0);
}
''')
    exe = Path(tmp) / 'font_test'
    subprocess.run(['gcc', '-std=c11', '-Wall', '-Wextra', '-Werror',
                    '-I' + str(root/'Core/Inc'), str(source), str(font),
                    '-o', str(exe)], check=True)
    subprocess.run([str(exe)], check=True)
print('PASS: 95 original ASCII glyphs, 4370-byte table, all 256 lookup inputs')
