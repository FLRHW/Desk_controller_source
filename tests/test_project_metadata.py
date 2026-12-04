"""Check the actual CubeIDE/CubeMX/build/launch graph after the project rename."""
from pathlib import Path
import json,xml.etree.ElementTree as ET
r=Path(__file__).resolve().parents[1]
name='Desk_controller'
assert ET.parse(r/'.project').findtext('name')==name
c=ET.parse(r/'.cproject')
configs=[x for x in c.iter('configuration') if x.get('artifactExtension')=='elf']
assert {x.get('name') for x in configs}=={'Debug','Release'}
for x in configs:
 assert x.get('artifactName')=='${ProjName}'
 builder=next(x.iter('builder'));assert builder.get('buildPath')=='${workspace_loc:/'+name+'}/'+x.get('name')
 assert any(o.get('superClass','').endswith('.c.linker.option.script') and '${ProjName}/STM32G431K8TX_FLASH.ld' in o.get('value','') for o in x.iter('option'))
 assert any(v.get('value')=='-flto-partition=one' for v in x.iter('listOptionValue'))
props=dict(line.split('=',1) for line in (r/(name+'.ioc')).read_text().splitlines() if '=' in line)
assert props['ProjectManager.ProjectFileName']==name+'.ioc'
assert props['ProjectManager.ProjectName']==name
assert not (r/'Touch.ioc').exists()
for old in ('Touch.elf','Touch.map','Touch.list'):assert not (r/'Debug'/old).exists()
launches=list(r.glob('*.launch'));assert [p.name for p in launches]==[name+' Debug.launch']
l=ET.parse(launches[0]).getroot();attrs={x.get('key'):x.get('value') for x in l if x.get('value') is not None}
assert attrs['org.eclipse.cdt.launch.PROJECT_ATTR']==name
assert attrs['org.eclipse.cdt.launch.PROGRAM_NAME']=='Debug/'+name+'.elf'
assert attrs['org.eclipse.cdt.launch.PROJECT_BUILD_CONFIG_ID_ATTR']==next(x for x in configs if x.get('name')=='Debug').get('id')
loads=json.loads(attrs['com.st.stm32cube.ide.mcu.debug.launch.loadList'])['fItems']
assert len(loads)==1 and loads[0]['fPath']=='Debug/'+name+'.elf' and loads[0]['fProjectName']==name
assert any(x.get('value')=='/'+name for x in l.iter('listEntry'))
assert attrs['com.st.stm32cube.ide.mcu.debug.stlink.log_file']=='${workspace_loc:/'+name+'/Debug/st-link_gdbserver_log.txt}'
make=(r/'Debug/makefile').read_text()
assert 'BUILD_ARTIFACT_NAME := '+name in make and '-T"../STM32G431K8TX_FLASH.ld"' in make
assert '/mnt/Data/' not in make
for p in [r/'.project',r/'.cproject',r/(name+'.ioc'),launches[0],r/'Debug/makefile',r/'scripts/check_firmware_build.py']:
 text=p.read_text();assert 'StrobeHMI' not in text and 'Touch.elf' not in text and 'Touch.ioc' not in text,p
print('PASS: coherent Desk_controller project/Debug/Release/IOC/launch outputs, relative linker path, one current launch')
