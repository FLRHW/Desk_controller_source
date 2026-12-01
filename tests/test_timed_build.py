"""CubeIDE and the reproducible ARM builder must both compile AND link with LTO."""
from pathlib import Path
import xml.etree.ElementTree as ET
root=Path(__file__).resolve().parents[1]
tree=ET.parse(root/'.cproject')
ids=[e.get('id') for e in tree.findall('.//option') if e.get('id')]
assert len(ids)==len(set(ids)), 'duplicate CubeIDE option IDs'
for config in tree.findall('.//cconfiguration'):
 for kind in ('c.compiler','c.linker'):
  tool=config.find('.//tool[@superClass="com.st.stm32cube.ide.mcu.gnu.managedbuild.tool.'+kind+'"]')
  assert tool is not None
  flags=[e.get('value') for e in tool.findall('.//listOptionValue')]
  assert '-flto' in flags,(kind,flags)
fragments=list((root/'Debug').rglob('subdir.mk'))
assert fragments
for p in fragments:
 for line in p.read_text().splitlines():
  if 'arm-none-eabi-gcc' in line and '-std=gnu11' in line:assert '-flto' in line,p
link=next(l for l in (root/'Debug/makefile').read_text().splitlines() if 'arm-none-eabi-gcc' in l)
assert '-flto' in link
assert "'--specs=nano.specs', '-flto'" in (root/'scripts/check_firmware_build.py').read_text()
print('PASS: unique CubeIDE settings and compiler/linker/generated/reproducible LTO flags')
