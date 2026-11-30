.intel_syntax noprefix

# Stock BFI geometry stays in place. The engine multiplies advances, rectangles,
# and line height by these per-call scale fields in both layout and drawing.
.macro font_path name, args, continuation
.global scale_\name
scale_\name:
    cmp dword ptr [active_font], ecx
    je stock_\name
    push ebp
    mov ebp, esp
    push ecx
    push dword ptr [active_font]
    push dword ptr [ecx+0x28]
    push dword ptr [ecx+0x2c]
    mov dword ptr [active_font], ecx
    cmp dword ptr [ecx+0x28], 0xbf800000
    jne 1f
    cmp dword ptr [ecx+0x2c], 0xbf800000
    jne 1f
    # Resolution rows explicitly pass -1 on both axes to request stock sizing.
    mov dword ptr [ecx+0x28], 0x3f800000
    mov dword ptr [ecx+0x2c], 0x3f800000
    jmp 2f
1:
    fild dword ptr [scale_percent]
    fmul dword ptr [one_percent]
    fld st(0)
    fmul dword ptr [ecx+0x28]
    fstp dword ptr [ecx+0x28]
    fmul dword ptr [ecx+0x2c]
    fstp dword ptr [ecx+0x2c]
2:
    .set arg_offset, (4 + 4*\args)
    .rept \args
        push dword ptr [ebp+arg_offset]
        .set arg_offset, arg_offset-4
    .endr
    call stock_\name
    mov ecx, dword ptr [ebp-4]
    pop edx
    mov dword ptr [ecx+0x2c], edx
    pop edx
    mov dword ptr [ecx+0x28], edx
    pop edx
    mov dword ptr [active_font], edx
    leave
    ret (4*\args)
stock_\name:
    push ebp
    mov ebp, esp
    and esp, -8
    jmp \continuation
.endm

.text
font_path draw, 5, 0x412626
font_path wrap, 5, 0x412956
font_path measure, 3, 0x412d46

# WinMain's idle path calls 0x5652a0 before updating/rendering the game.
.global hotkey_frame
hotkey_frame:
    pushad
    cmp dword ptr [key_state], 0
    jne check_focus
    push offset user32_name
    call dword ptr [0x6841d0]  # GetModuleHandleA
    test eax, eax
    jz frame_done
    mov ebx, eax
    push offset foreground_name
    push ebx
    call dword ptr [0x6842e0]  # GetProcAddress
    test eax, eax
    jz frame_done
    mov dword ptr [foreground], eax
    push offset key_state_name
    push ebx
    call dword ptr [0x6842e0]
    test eax, eax
    jz frame_done
    mov dword ptr [key_state], eax
check_focus:
    call dword ptr [foreground]
    test eax, eax
    jz unfocused
    cmp eax, dword ptr [0x85e0b4]  # primary HWND
    jne unfocused
    push 0x79                  # F10
    call dword ptr [key_state]
    movzx ebx, ax
    shr ebx, 15
    push 0x7a                  # F11
    call dword ptr [key_state]
    movzx eax, ax
    shr eax, 15
    lea ebx, [ebx+eax*2]
    mov eax, dword ptr [last_keys]
    mov dword ptr [last_keys], ebx
    not eax
    and eax, ebx
    cmp eax, 1
    je smaller
    cmp eax, 2
    jne frame_done
    mov eax, dword ptr [scale_percent]
    add eax, dword ptr [step_percent]
    mov edx, 300
    cmp eax, edx
    cmovg eax, edx
    jmp update_scale
smaller:
    mov eax, dword ptr [scale_percent]
    sub eax, dword ptr [step_percent]
    mov edx, 100
    cmp eax, edx
    cmovl eax, edx
update_scale:
    mov dword ptr [scale_percent], eax
    jmp frame_done
unfocused:
    mov dword ptr [last_keys], 3
frame_done:
    popad
    jmp 0x5652a0

# F10 is normally a Windows menu accelerator. Consume its unmodified window
# messages after reading the physical press above. DirectInput is untouched.
.global dispatch_key
dispatch_key:
    mov eax, dword ptr [esp+4]
    mov edx, dword ptr [eax]
    cmp edx, dword ptr [0x85e0b4]
    jne dispatch_original
    cmp dword ptr [eax+8], 0x79
    jne dispatch_original
    test dword ptr [eax+12], 0x20000000
    jne dispatch_original
    mov edx, dword ptr [eax+4]
    and edx, 0xfffffffa
    cmp edx, 0x100
    jne dispatch_original
    xor eax, eax
    ret 4
dispatch_original:
    jmp dword ptr [0x6843c8]

user32_name: .asciz "USER32.dll"
foreground_name: .asciz "GetForegroundWindow"
key_state_name: .asciz "GetAsyncKeyState"

.data
.global scale_percent, step_percent
scale_percent: .long 100
step_percent: .long 20
active_font: .long 0
one_percent: .float 0.01
foreground: .long 0
key_state: .long 0
last_keys: .long 3
