"""Keyboard menus without third-party dependencies; line input fallback."""
import os
import sys
from contextlib import contextmanager

def tr(lang, en, zh):
    return zh if lang == "zh" else en

@contextmanager
def keyboard():
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        yield None
        return
    if os.name == "nt":
        import msvcrt
        import ctypes
        kernel = ctypes.windll.kernel32
        handle = kernel.GetStdHandle(-11)
        mode = ctypes.c_ulong()
        if not kernel.GetConsoleMode(handle, ctypes.byref(mode)) or not kernel.SetConsoleMode(handle, mode.value | 4):
            yield None
            return
        def read():
            c = msvcrt.getwch()
            if c in ("\x00", "\xe0"):
                return {"H":"up", "P":"down"}.get(msvcrt.getwch(), "")
            return {"\r":"enter", "\x03":"quit", "\x1b":"quit"}.get(c, c.lower())
        try:
            yield read
        finally:
            kernel.SetConsoleMode(handle, mode.value)
    else:
        import termios
        import tty
        import select
        fd = sys.stdin.fileno()
        old = termios.tcgetattr(fd)
        def read():
            c = os.read(fd, 1)
            if c == b"\x1b":
                if not select.select([fd], [], [], .15)[0]:
                    return "quit"
                second = os.read(fd, 1)
                if second == b"[" and select.select([fd], [], [], .15)[0]:
                    return {b"A":"up", b"B":"down"}.get(os.read(fd, 1), "")
                return ""
            return {b"\r":"enter", b"\n":"enter", b"\x03":"quit", b"": "quit"}.get(c, c.decode("ascii", errors="ignore").lower())
        try:
            tty.setraw(fd)
            yield read
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old)

def screen(lines, previous=0):
    if previous:
        sys.stdout.write(f"\x1b[{previous}A")
    for line in lines:
        sys.stdout.write("\r\x1b[2K" + line + "\r\n")
    sys.stdout.flush()
    return len(lines)

def language():
    with keyboard() as read:
        if read:
            index, prev = 0, 0
            while True:
                prev = screen(["Shadowrocket | Language / 语言", "",
                               (" > " if index == 0 else "   ")+"English",
                               (" > " if index == 1 else "   ")+"简体中文",
                               "", "Up/Down + Enter"], prev)
                key = read()
                if key in {"up","down"}: index = 1-index
                elif key in {"1","2"}: return "en" if key=="1" else "zh"
                elif key == "enter": return ("en","zh")[index]
                elif key in {"q","quit"}: raise KeyboardInterrupt
    while True:
        answer = input("Language / 语言 [1 English / 2 简体中文]: ").strip()
        if answer in {"1","2",""}: return "zh" if answer=="2" else "en"

def select_modules(order, initial, required, descriptions, lang):
    enabled = set(initial) | set(required)
    def action(key, cursor):
        if key == "a": enabled.update(order)
        elif key == "m": enabled.intersection_update(required)
        elif key == " " and order[cursor] not in required: enabled.symmetric_difference_update({order[cursor]})
    def rows(cursor=None):
        out = [tr(lang,"Select modules","选择业务模块"), ""]
        for i, key in enumerate(order):
            check = "√" if key in enabled else " "
            suffix = tr(lang," (required)","（必选）") if key in required else ""
            desc = descriptions.get(key, "")
            out.append(f"{' >' if i==cursor else '  '} {i+1:2}. [{check}] {key}{suffix}  {desc}")
        out += ["",tr(lang,"Up/Down: move | Space: toggle | A: all | M: minimal | Enter: next | Q: quit",
                        "↑/↓ 移动 | 空格 切换 | A 全选 | M 最小 | Enter 下一步 | Q 退出")]
        return out
    with keyboard() as read:
        if read:
            cursor, prev = 0, 0
            while True:
                prev = screen(rows(cursor), prev)
                key = read()
                if key == "up": cursor = (cursor-1)%len(order)
                elif key == "down": cursor = (cursor+1)%len(order)
                elif key == "enter": return enabled
                elif key in {"q","quit"}: raise KeyboardInterrupt
                else: action(key,cursor)
    while True:
        print("\n".join(rows()))
        choice = input(tr(lang,"Numbers (5,9), A/M, Enter or Q: ","编号（5,9）、A/M、Enter 或 Q：")).strip().lower()
        if not choice: return enabled
        if choice == "q": raise KeyboardInterrupt
        if choice in {"a","m"}: action(choice,0); continue
        try:
            indexes = [int(x.strip())-1 for x in choice.split(",")]
            if any(i<0 or i>=len(order) for i in indexes): raise ValueError
        except ValueError:
            print(tr(lang,"Invalid selection.","选择无效。")); continue
        for i in dict.fromkeys(indexes): action(" ",i)
