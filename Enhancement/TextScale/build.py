"""Build the settings panel, link its x86 code, and replay an isolated upgrade."""
import base64
import hashlib
import json
import os
import re
import struct
import subprocess
import tempfile
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
NAME = 'Inquisitor_体验优化1.8.zip'
TOOL_DIR = 'Inquisitor体验优化'
SETTINGS = f'{TOOL_DIR}/Settings.ps1'
MANIFEST = f'{TOOL_DIR}/manifest.json'
CHECKSUMS = f'{TOOL_DIR}/SHA256SUMS.txt'
RUNTIME = f'{TOOL_DIR}/runtime.bin'
PANEL = 'Inquisitor体验优化设置.exe'
CODE = 0x862000
DATA = 0x863000
HOOKS = {
    'scale_draw': (0x12620, '558bec83e4f8', 0xe9),
    'scale_wrap': (0x12950, '558bec83e4f8', 0xe9),
    'scale_measure': (0x12d40, '558bec83e4f8', 0xe9),
    'hotkey_frame': (0x12604f, 'e84cf20300', 0xe8),
    'dispatch_key': (0x12603e, 'ff15c8436800', 0xe8),
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def link_runtime(work):
    obj = work / 'runtime.o'
    image = work / 'runtime.exe'
    subprocess.run(['as', '--32', '-o', obj, HERE / 'runtime_scale.s'], check=True)
    subprocess.run(['ld', '-m', 'i386pe', '--image-base', '0x400000',
                    '--section-start', f'.text={CODE:#x}', '--section-start', f'.data={DATA:#x}',
                    '--disable-reloc-section', '--disable-dynamicbase', '-e', 'scale_draw',
                    '-o', image, obj], check=True)
    sections = []
    for section in ('.text', '.data'):
        binary = work / f'{section[1:]}.bin'
        subprocess.run(['objcopy', '-j', section, '-O', 'binary', image, binary], check=True)
        sections.append(binary.read_bytes())
    symbols = {}
    for line in subprocess.check_output(['nm', '-n', image], text=True).splitlines():
        match = re.fullmatch(r'([\da-fA-F]+)\s+\w\s+(\w+)', line)
        if match:
            symbols[match[2]] = int(match[1], 16)
    assert symbols['scale_percent'] == DATA and symbols['step_percent'] == DATA + 4
    index = [symbols[name] - CODE for name in HOOKS]
    header = struct.pack('<7I', *index, *(len(section) for section in sections))
    return header + b''.join(sections), symbols, sections


def make_zip(path, runtime):
    source = {p.relative_to(HERE / 'Files').as_posix(): p.read_bytes()
              for p in (HERE / 'Files').rglob('*') if p.is_file()}
    source[RUNTIME] = runtime
    manifest = json.loads(source[MANIFEST])
    manifest['runtime_sha256'] = sha(runtime)
    source[MANIFEST] = (json.dumps(manifest, indent=2) + '\n').encode()
    panel = path.with_name(PANEL)
    compiler = Path(os.environ['WINDIR']) / 'Microsoft.NET/Framework/v4.0.30319/csc.exe'
    subprocess.run([compiler, '/nologo', '/target:winexe', '/optimize+',
                    '/r:System.Windows.Forms.dll', '/r:System.Drawing.dll', '/r:System.Web.Extensions.dll',
                    f'/out:{panel}', HERE / 'SettingsPanel.cs'], check=True)
    source[PANEL] = panel.read_bytes()
    source[CHECKSUMS] = ''.join(f'{sha(data)}  {name}\n' for name, data in sorted(source.items())).encode()
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as archive:
        for name, data in sorted(source.items()):
            archive.writestr(name, data)
    return manifest


def run_settings(root, action, percent=100, step=20, script=None, expected=True):
    args = ['powershell.exe', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', script or root / SETTINGS,
            '-Action', action, '-Percent', str(percent), '-GameRoot', root]
    if script is None:
        args += ['-Step', str(step)]
    result = subprocess.run(args, capture_output=True)
    assert (result.returncode == 0) == expected, (result.stdout, result.stderr)
    return result.stdout


def verify_status(root, state, percent=100, step=20):
    actual = json.loads(run_settings(root, 'status').decode('utf-8'))
    assert actual == {'state': state, 'percent': percent, 'step': step}, actual


def verify_panel(path):
    # Construct the form without showing it or processing desktop input.
    script = f"""
    $ErrorActionPreference = 'Stop'
    [Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
    $type = [Reflection.Assembly]::LoadFrom('{str(path).replace("'", "''")}').GetType('SettingsPanel', $true)
    $form = [Activator]::CreateInstance($type, $true)
    try {{
        $before = @($form.Controls | ForEach-Object {{ $_.Text }})
        $step = $type.GetField('step', 'Instance,NonPublic').GetValue($form)
        $step.Value = [decimal]0.35
        @{{ initial = $before; updated = @($form.Controls | ForEach-Object {{ $_.Text }}) }} | ConvertTo-Json -Compress
    }}
    finally {{ $form.Dispose() }}
    """
    encoded = base64.b64encode(script.encode('utf-16-le')).decode('ascii')
    output = subprocess.check_output(['powershell.exe', '-NoProfile', '-STA', '-EncodedCommand', encoded])
    labels = json.loads(output.decode('utf-8'))
    assert {'安装补丁', '卸载补丁', '恢复默认'}.issubset(labels['initial'])
    for state, increment in (('initial', '0.2'), ('updated', '0.35')):
        note, = (label for label in labels[state] if label.startswith('重要说明'))
        assert f'F11 放大 {increment} 倍' in note and f'F10 缩小 {increment} 倍' in note
        assert '可以按多次' in note and '对话框文字大小都会实时刷新' in note


def verify_exe(stock, installed, symbols, sections, percent, step):
    import pefile

    image = pefile.PE(data=installed)
    original = pefile.PE(data=stock)
    assert image.OPTIONAL_HEADER.SizeOfImage == 0x464000
    assert image.FILE_HEADER.NumberOfSections == 7
    assert image.OPTIONAL_HEADER.AddressOfEntryPoint == original.OPTIONAL_HEADER.AddressOfEntryPoint
    for section, name, address, flags in zip(
        image.sections[-2:], (b'.zftext', b'.zfdata'), (CODE, DATA), (0x60000020, 0xc0000040)
    ):
        assert section.Name.rstrip(b'\0') == name
        assert section.VirtualAddress + 0x400000 == address and section.Characteristics == flags
    assert image.get_data(CODE - 0x400000, len(sections[0])) == sections[0]
    assert image.get_data(DATA - 0x400000, len(sections[1])) == struct.pack('<2I', percent, step) + sections[1][8:]
    verified = bytearray(installed[:len(stock)])
    for name, (offset, opcode, branch) in HOOKS.items():
        replaced = bytes.fromhex(opcode)
        assert stock[offset:offset + len(replaced)] == replaced
        assert installed[offset] == branch
        destination = 0x400000 + offset + 5 + struct.unpack_from('<i', installed, offset + 1)[0]
        assert destination == symbols[name]
        if len(replaced) == 6:
            assert installed[offset + 5] == 0x90
        verified[offset:offset + len(replaced)] = replaced
    for offset in (0xcc229, 0xcc22f):
        assert installed[offset:offset + 6] == bytes.fromhex('68000080bf90')
        verified[offset:offset + 6] = stock[offset:offset + 6]
    pe = original.DOS_HEADER.e_lfanew
    optional = pe + 24
    table = optional + original.FILE_HEADER.SizeOfOptionalHeader + 5 * 40
    verified[pe + 6:pe + 8] = stock[pe + 6:pe + 8]
    for offset in (4, 8, 56, 64):
        verified[optional + offset:optional + offset + 4] = stock[optional + offset:optional + offset + 4]
    verified[table:table + 80] = stock[table:table + 80]
    assert verified == stock


def check_install(work, package, manifest, symbols, sections):
    root = work / 'game'
    with zipfile.ZipFile(package) as archive:
        assert archive.testzip() is None
        for line in archive.read(CHECKSUMS).decode().splitlines():
            expected, name = line.split('  ', 1)
            assert sha(archive.read(name)) == expected
        archive.extractall(root)
    verify_panel(root / PANEL)
    game = root / 'Game'
    game.mkdir()
    verify_status(root, 'missing_game')
    exe = game / 'Inquisitor.exe'
    baseline = PROJECT / 'Game/.zfy-inquisitor-text-scale/Inquisitor.exe.original'
    stock = (baseline if baseline.is_file() else PROJECT / 'Game/Game/Inquisitor.exe').read_bytes()
    assert sha(stock) == manifest['exe_sha256']
    exe.write_bytes(stock)
    verify_status(root, 'not_installed')
    chinese = game / '03_zh.dat'
    overlay = game / '04_inquisitor_text_scale.dat'
    for name in ('d3dparams.ini', 'gfx.ini', 'sample.sav'):
        (game / name).write_bytes(b'preserved')

    results = {}
    for version in ('1.0', '1.1'):
        with zipfile.ZipFile(PROJECT / 'Dispatch' / f'Inquisitor_子非鱼汉化{version}.zip') as main_patch:
            data = main_patch.read(next(n for n in main_patch.namelist() if n.endswith('/03_zh.dat')))
        assert sha(data) in manifest['chinese_sha256']
        chinese.write_bytes(data)
        for percent, step in ((100, 20), (200, 20), (241, 13), (300, 100)):
            run_settings(root, 'apply', percent, step)
            assert not overlay.exists()
            verify_exe(stock, exe.read_bytes(), symbols, sections, percent, step)
            results[f'{version}:{percent}:{step}'] = sha(exe.read_bytes())
        verify_status(root, 'installed', 300, 100)
        with exe.open('rb'):
            run_settings(root, 'apply', 200, expected=False)
        assert sha(exe.read_bytes()) == results[f'{version}:300:100']
        run_settings(root, 'apply', 200)
        assert sha(exe.read_bytes()) == results[f'{version}:200:20']
        run_settings(root, 'defaults', 300, 60)
        verify_status(root, 'installed')
        assert sha(exe.read_bytes()) == results[f'{version}:100:20']
        run_settings(root, 'apply', 200)
        run_settings(root, 'restore')
        assert exe.read_bytes() == stock and chinese.read_bytes() == data
        verify_status(root, 'not_installed', 200, 20)
        overlay.write_bytes(b'unrecognized font overlay')
        verify_status(root, 'unknown', 200, 20)
        overlay.unlink()
        run_settings(root, 'defaults')
        verify_status(root, 'not_installed')
        assert exe.read_bytes() == stock
    previous = PROJECT / 'Dispatch/Inquisitor_体验优化1.3.zip'
    if previous.is_file():
        old = work / 'v13'
        with zipfile.ZipFile(previous) as archive:
            archive.extractall(old)
        run_settings(root, 'apply', 200, script=old / SETTINGS)
        verify_status(root, 'legacy', 200, 20)
        old_exe = exe.read_bytes()
        old_overlay = overlay.read_bytes()
        with exe.open('rb'):
            run_settings(root, 'apply', 200, expected=False)
        assert exe.read_bytes() == old_exe and overlay.read_bytes() == old_overlay
        run_settings(root, 'apply', 200)
        assert not overlay.exists()
        assert sha(exe.read_bytes()) == results['1.1:200:20']
        run_settings(root, 'restore')
        verify_status(root, 'not_installed', 200, 20)
    assert exe.read_bytes() == stock
    previous_runtime = PROJECT / 'Dispatch/Inquisitor_体验优化1.5.zip'
    if previous_runtime.is_file():
        old = work / 'v15'
        with zipfile.ZipFile(previous_runtime) as archive:
            archive.extractall(old)
        run_settings(root, 'apply', 241, script=old / SETTINGS)
        verify_status(root, 'legacy', 241, 20)
        run_settings(root, 'apply', 241, 13)
        verify_status(root, 'installed', 241, 13)
        assert sha(exe.read_bytes()) == results['1.1:241:13']
        run_settings(root, 'restore')
        assert exe.read_bytes() == stock
    assert all((game / name).read_bytes() == b'preserved'
               for name in ('d3dparams.ini', 'gfx.ini', 'sample.sav'))
    return results, previous.is_file(), previous_runtime.is_file()


def main():
    with tempfile.TemporaryDirectory(prefix='inquisitor_runtime_') as temp:
        work = Path(temp)
        runtime, symbols, sections = link_runtime(work)
        path = work / NAME
        manifest = make_zip(path, runtime)
        results, migration, runtime_migration = check_install(work, path, manifest, symbols, sections)
        from verify_runtime import verify_runtime
        verify_runtime(symbols, sections)
        destination = PROJECT / 'Dispatch' / NAME
        destination.write_bytes(path.read_bytes())
        report = {'archive': NAME, 'sha256': sha(path.read_bytes()), 'installed_test_hashes': results,
                  'migration_from_1_3_checked': migration, 'rollback_and_retry_checked': True,
                  'migration_from_1_5_checked': runtime_migration,
                  'installation_status_replay': 'passed',
                  'panel_controls_and_defaults_replay': 'passed',
                  'x86_replay': 'passed', 'runtime_visual_check': 'pending'}
        (HERE / 'build_report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
        print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
