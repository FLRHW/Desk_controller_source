#!/usr/bin/env python3
"""Build the CubeIDE Debug source set in isolation and report target memory use.

Requires a complete checkout and Arm GNU Toolchain (arm-none-eabi-gcc/size).
Does not overwrite tracked Debug products. No hardware is programmed.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--toolchain-dir', type=Path, help='Directory containing arm-none-eabi-gcc')
    parser.add_argument('--out', type=Path, help='Build directory (default: new temporary directory)')
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    compiler = str(args.toolchain_dir / 'arm-none-eabi-gcc') if args.toolchain_dir else shutil.which('arm-none-eabi-gcc')
    if not compiler:
        parser.error('Arm GNU Toolchain not found; use --toolchain-dir /path/to/bin')
    compiler = str(Path(compiler).resolve())
    build = args.out.resolve() if args.out else Path(tempfile.mkdtemp(prefix='touch-arm-build-'))
    if build == root / 'Debug' or build == root:
        parser.error('Choose an isolated output directory')
    build.mkdir(parents=True, exist_ok=True)
    sources = set()
    for fragment in (root / 'Debug').rglob('subdir.mk'):
        sources.update(name for name in re.findall(r'\.\./([^\s\\"]+\.(?:c|s))', fragment.read_text()) if '%' not in name)
    if not sources or not any(name.endswith('hmi.c') for name in sources):
        parser.error('Debug source fragments missing; run from a complete repository checkout')
    includes = ['Core/Inc', 'Drivers/STM32G4xx_HAL_Driver/Inc', 'Drivers/CMSIS/Device/ST/STM32G4xx/Include',
                'Drivers/CMSIS/Include', 'Drivers/STM32G4xx_HAL_Driver/Inc/Legacy', 'USB_Device/App',
                'USB_Device/Target', 'Middlewares/ST/STM32_USB_Device_Library/Core/Inc',
                'Middlewares/ST/STM32_USB_Device_Library/Class/CDC/Inc']
    common = ['-mcpu=cortex-m4', '-mfpu=fpv4-sp-d16', '-mfloat-abi=hard', '-mthumb', '--specs=nano.specs', '-flto', '-flto-partition=one']
    objects = []
    for name in sorted(sources):
        source, obj = root / name, build / (name + '.o')
        obj.parent.mkdir(parents=True, exist_ok=True)
        cmd = [compiler, *common, '-c', str(source), '-o', str(obj), '-g3', '-Os', '-ffunction-sections',
               '-fdata-sections', '-fstack-usage', '-Wall', '-DDEBUG', '-DSTM32G431xx', '-DUSE_FULL_LL_DRIVER',
               '-DUSE_HAL_DRIVER', *['-I' + str(root / inc) for inc in includes]]
        if source.suffix == '.c':
            cmd += ['-std=gnu11']
        subprocess.run(cmd, check=True)
        objects.append(str(obj))
    subprocess.run([compiler, *common, '-fstack-usage', '-save-temps', '--specs=nosys.specs', '-static', '-T' + str(root / 'STM32G431K8TX_FLASH.ld'),
                    '-Wl,--gc-sections', '-Wl,-Map=' + str(build / 'Desk_controller.map'), '-Wl,--print-memory-usage',
                    '-o', str(build / 'Desk_controller.elf'), *objects, '-Wl,--start-group', '-lc', '-lm', '-Wl,--end-group'], check=True)
    size_tool = str(Path(compiler).with_name('arm-none-eabi-size'))
    sized = subprocess.check_output([size_tool, str(build / 'Desk_controller.elf')], text=True)
    print(sized, end='')
    text_size, data, bss = map(int, sized.splitlines()[-1].split()[:3])
    report = {
        'compiler': subprocess.check_output([compiler, '--version'], text=True).splitlines()[0],
        'optimisation': '-Os with single-partition LTO, function/data sections, linker gc-sections, nano/newlib, hard-float Cortex-M4',
        'flash_image_bytes': text_size + data, 'flash_region_bytes': 62 * 1024,
        'flash_free_bytes': 62 * 1024 - text_size - data,
        'ram_data_bss_bytes': data + bss, 'ram_region_bytes': 32 * 1024,
        'source_sha256': {name: hashlib.sha256((root / name).read_bytes()).hexdigest() for name in sorted(sources)},
        'linker_script_sha256': hashlib.sha256((root / 'STM32G431K8TX_FLASH.ld').read_bytes()).hexdigest(),
        'notes': 'Target link/size evidence only; not hardware validation. RAM bss includes linker heap/stack reservation; inspect map and .su for alignment/stack details.'
    }
    (build / 'BUILD_REPORT.json').write_text(json.dumps(report, indent=2) + '\n')
    print('Build outputs:', build)


if __name__ == '__main__':
    main()

