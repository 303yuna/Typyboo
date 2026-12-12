# -*- coding: utf-8 -*-
"""
Typyboo 独立守护（照 ScreenClockGuard 那套做的）

只干一件事：主程序 Typyboo.exe 不在了，就用 shell 把它拉起来。

为什么要单独做成 exe：
    原来是主程序带 --guard 参数拉自己，主程序和守护进程名都叫 Typyboo.exe，
    在任务管理器里一按名字结束就全没了——保活链跟着断。独立成
    TypybooGuard.exe 后进程名不一样，杀主程序杀不到守护。

权限：从已提权的主程序用 CreateProcess 起它，继承管理员令牌，不弹 UAC；
      反过来它拉起带 uac_admin 的 Typyboo.exe 时因为自己已经是管理员，
      ShellExecute "open" 也不会弹窗。
"""
import os
import sys
import time
import ctypes
import subprocess
from ctypes import wintypes

MAIN_MUTEX = "TypybooMain_Alive_883b"
GUARD_MUTEX = "TypybooGuard_Alive_883b"
MAIN_EXE_NAME = "Typyboo.exe"

SYNCHRONIZE = 0x00100000
ERROR_ALREADY_EXISTS = 183
CREATE_NO_WINDOW = 0x08000000

kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
kernel32.OpenMutexW.restype = wintypes.HANDLE
kernel32.CreateMutexW.restype = wintypes.HANDLE


def data_dir():
    d = os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")),
                     "Typyboo")
    try:
        os.makedirs(d, exist_ok=True)
    except Exception:
        pass
    return d


DATA_DIR = data_dir()
QUIT_FLAG = os.path.join(DATA_DIR, "quit.flag")
MAIN_PATH = os.path.join(DATA_DIR, "main.path")
LOG = os.path.join(DATA_DIR, "guard.log")


def log(msg):
    line = "[%s] %s" % (time.strftime("%H:%M:%S"), msg)
    try:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass


def main_exe_path():
    """主程序把真实路径写在 main.path，守护照着它拉，避免装多处时拉错。"""
    try:
        with open(MAIN_PATH, encoding="utf-8") as f:
            p = f.read().strip()
        if p and os.path.isfile(p):
            return p
    except Exception:
        pass
    here = os.path.dirname(os.path.abspath(sys.executable))
    p = os.path.join(here, MAIN_EXE_NAME)
    return p if os.path.isfile(p) else None


def main_alive():
    """先开主程序持有的命名互斥体；跨权限打不开时退回数进程名。"""
    try:
        h = kernel32.OpenMutexW(SYNCHRONIZE, False, MAIN_MUTEX)
        if h:
            kernel32.CloseHandle(h)
            return True
    except Exception:
        pass
    try:
        out = subprocess.run(
            ["tasklist", "/fi", "IMAGENAME eq %s" % MAIN_EXE_NAME, "/nh"],
            capture_output=True, timeout=8, creationflags=CREATE_NO_WINDOW)
        txt = (out.stdout or b"").decode("mbcs", "ignore").lower()
        return MAIN_EXE_NAME.lower() in txt
    except Exception:
        return False


_guard_handle = None


def guard_running():
    """守护自己也只留一个。句柄必须留住，否则互斥体跟着被回收。"""
    global _guard_handle
    try:
        _guard_handle = kernel32.CreateMutexW(None, False, GUARD_MUTEX)
        return ctypes.get_last_error() == ERROR_ALREADY_EXISTS
    except Exception:
        return False


def launch_main():
    exe = main_exe_path()
    if not exe:
        log("找不到主程序 exe")
        return False
    try:
        # 守护已提权，ShellExecute open 一个 requireAdministrator 的 exe
        # 不会弹 UAC（同一完整性级别）。返回值 > 32 才算成功。
        h = ctypes.windll.shell32.ShellExecuteW(
            None, "open", exe, "", os.path.dirname(exe), 1)
        ok = int(h) > 32
        if not ok:
            log("shell 启动失败，返回 %s" % h)
        return ok
    except Exception as e:
        log("启动异常 %r" % e)
        return False


def run():
    log("===== 守护启动 pid=%d =====" % os.getpid())
    if guard_running():
        log("已有守护在跑，本次退出")
        return

    if not main_alive():
        ok = launch_main()
        log("主程序不在，拉起: %s" % ("成功" if ok else "失败"))
        time.sleep(6)
        log("6 秒后主程序: %s" % ("在跑" if main_alive() else "没起来"))

    miss = 0
    while True:
        try:
            if os.path.exists(QUIT_FLAG):
                log("quit flag，守护停止")
                try:
                    os.remove(QUIT_FLAG)
                except Exception:
                    pass
                return
            if not main_alive():
                miss += 1
                log("检测到主程序不在（第 %d 次），重新拉起" % miss)
                launch_main()
                time.sleep(6)
        except Exception as e:
            log("守护循环异常 %r" % e)
        time.sleep(2)


if __name__ == "__main__":
    run()
