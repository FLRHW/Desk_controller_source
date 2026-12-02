"""CubeIDE and the reproducible ARM build must use the size-tested link configuration."""
from pathlib import Path
import xml.etree.ElementTree as ET
r=Path(__file__).resolve().parents[1]
options=[o for o in ET.parse(r/'.cproject').iter('option') if o.get('superClass','').endswith('.c.linker.option.otherflags')]
assert len(options)==2
for option in options:
 flags={v.get('value') for v in option.findall('listOptionValue')}
 assert {'-flto','-flto-partition=one'}<=flags
assert '-flto-partition=one' in (r/'Debug/makefile').read_text()
assert '-flto-partition=one' in (r/'scripts/check_firmware_build.py').read_text()
assert (r/'Debug/Core/Src/subdir.mk').read_text().count('../Core/Src/desk_usb.c')==1
assert (r/'Debug/objects.list').read_text().count('./Core/Src/desk_usb.o')==1
print('PASS: Debug/Release CubeIDE, generated make and reproducible ARM script retain single-partition LTO and USB source')
