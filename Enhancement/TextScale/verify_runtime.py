"""Replay x86 patch code offline with stand-ins for engine and Win32 calls."""
import math
import struct

from unicorn import UC_ARCH_X86, UC_HOOK_CODE, UC_MODE_32, Uc
from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_EBP, UC_X86_REG_ECX, UC_X86_REG_ESP


def verify_runtime(symbols, sections):
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    for page, size in ((0x412000, 0x1000), (0x526000, 0x1000), (0x565000, 0x1000), (0x684000, 0x1000),
                       (0x85e000, 0x1000), (0x862000, 0x2000), (0x910000, 0x1000)):
        cpu.mem_map(page, size)
    cpu.mem_write(0x862000, sections[0])
    cpu.mem_write(0x863000, sections[1])
    end, stack, font, message = 0x910000, 0x910e00, 0x910100, 0x910180
    foreground, key_api, module_api, lookup_api, dispatch = (0x910010 + i * 4 for i in range(5))
    hwnd = 123
    window = hwnd
    pressed = set()
    dispatches = []

    def write_words(address, *values):
        cpu.mem_write(address, struct.pack(f'<{len(values)}I', *values))

    def read_words(address, count=1):
        return struct.unpack(f'<{count}I', cpu.mem_read(address, 4 * count))

    def invoke(name, args=(), this=0, register=0):
        write_words(stack, end, *args)
        cpu.reg_write(UC_X86_REG_ESP, stack)
        cpu.reg_write(UC_X86_REG_ECX, this)
        cpu.reg_write(UC_X86_REG_EAX, register)
        cpu.emu_start(symbols[name], end, count=800)
        assert cpu.reg_read(UC_X86_REG_ESP) == stack + 4 * (1 + len(args))
        return cpu.reg_read(UC_X86_REG_EAX)

    def observed_scale():
        return read_words(symbols['scale_percent'])[0]

    continuations = {0x412626: 5, 0x412956: 5, 0x412d46: 3}
    samples = []
    for address, count in continuations.items():
        cpu.mem_write(address, b'\x89\xec\x5d\xb8\x42\x00\x00\x00\xc2' + struct.pack('<H', count * 4))
    cpu.mem_write(0x5652a0, b'\xc3')
    cpu.mem_write(foreground, b'\xc3')
    cpu.mem_write(key_api, b'\xc2\x04\x00')
    cpu.mem_write(module_api, b'\xc2\x04\x00')
    cpu.mem_write(lookup_api, b'\xc2\x08\x00')
    cpu.mem_write(dispatch, b'\xc2\x04\x00')
    write_words(0x6841d0, module_api)
    write_words(0x6842e0, lookup_api)
    write_words(0x6843c8, dispatch)
    write_words(0x85e0b4, hwnd)

    def native_entry(uc, address, size, context):
        if address in continuations:
            scales = struct.unpack('<2f', uc.mem_read(font + 0x28, 8))
            args = read_words(uc.reg_read(UC_X86_REG_EBP) + 8, continuations[address])
            samples.append((scales, args))
        elif address == foreground:
            uc.reg_write(UC_X86_REG_EAX, window)
        elif address == key_api:
            key = read_words(uc.reg_read(UC_X86_REG_ESP) + 4)[0]
            assert key in (0x79, 0x7a)
            uc.reg_write(UC_X86_REG_EAX, 0x8000 if key in pressed else 0)
        elif address == module_api:
            pointer = read_words(uc.reg_read(UC_X86_REG_ESP) + 4)[0]
            assert bytes(uc.mem_read(pointer, 11)) == b'USER32.dll\0'
            uc.reg_write(UC_X86_REG_EAX, 1)
        elif address == lookup_api:
            handle, name = read_words(uc.reg_read(UC_X86_REG_ESP) + 4, 2)
            assert handle == 1
            api = bytes(uc.mem_read(name, 20)).split(b'\0')[0]
            uc.reg_write(UC_X86_REG_EAX, {b'GetForegroundWindow': foreground, b'GetAsyncKeyState': key_api}[api])
        elif address == dispatch:
            dispatches.append(read_words(message + 8)[0])
            uc.reg_write(UC_X86_REG_EAX, 0x41)

    cpu.hook_add(UC_HOOK_CODE, native_entry)
    write_words(symbols['scale_percent'], 200, 20)
    assert invoke('hotkey_frame', register=789) == 789
    pressed.add(0x79)
    invoke('hotkey_frame')
    assert observed_scale() == 180
    invoke('hotkey_frame')
    assert observed_scale() == 180
    pressed.clear()
    invoke('hotkey_frame')
    pressed.add(0x7a)
    invoke('hotkey_frame')
    assert observed_scale() == 200
    window = 456
    pressed.clear()
    invoke('hotkey_frame')
    pressed.add(0x79)
    invoke('hotkey_frame')
    window = hwnd
    invoke('hotkey_frame')
    assert observed_scale() == 200
    for start, key, finish in ((295, 0x7a, 300), (105, 0x79, 100)):
        write_words(symbols['scale_percent'], start, 37)
        pressed.clear()
        invoke('hotkey_frame')
        pressed.add(key)
        invoke('hotkey_frame')
        assert observed_scale() == finish
    write_words(symbols['scale_percent'], 200, 37)
    pressed.clear()
    invoke('hotkey_frame')
    pressed.add(0x7a)
    invoke('hotkey_frame')
    assert observed_scale() == 237

    write_words(symbols['scale_percent'], 180)
    for name, count in (('scale_draw', 5), ('scale_wrap', 5), ('scale_measure', 3)):
        args = tuple(range(100, 100 + count))
        for initial, expected in (((0.75, 1.25), (1.35, 2.25)), ((-1., -1.), (1., 1.))):
            original = struct.pack('<2f', *initial)
            cpu.mem_write(font + 0x28, original)
            assert invoke(name, args, font) == 0x42
            actual, received = samples[-1]
            assert received == args
            assert all(math.isclose(a, b, rel_tol=1e-6) for a, b in zip(actual, expected))
            assert cpu.mem_read(font + 0x28, 8) == original
            assert read_words(symbols['active_font'])[0] == 0
        write_words(symbols['active_font'], font)
        cpu.mem_write(font + 0x28, struct.pack('<2f', 1.5, 2.25))
        assert invoke(name, args, font) == 0x42
        assert samples[-1] == ((1.5, 2.25), args)
        assert read_words(symbols['active_font'])[0] == font
        write_words(symbols['active_font'], 0)

    for msg, key, flags, expected in ((0x104, 0x79, 0, 0), (0x105, 0x79, 0, 0),
                                       (0x104, 0x79, 0x20000000, 0x41), (0x100, 0x78, 0, 0x41)):
        write_words(message, hwnd, msg, key, flags)
        assert invoke('dispatch_key', (message,)) == expected
    assert dispatches == [0x79, 0x78]
