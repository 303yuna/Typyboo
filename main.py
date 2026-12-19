# -*- coding: utf-8 -*-
"""
Typyboo —— 桌面打字宠物
透明置顶的小挂件：敲键盘时角色会跳一下，窗口下方实时显示按过的按键。
右键 → 设置，面板分基本 / 图像 / 预设三页。
"""

import ctypes
import json
import math
import os
import subprocess
import sys
import time
import traceback
from ctypes import wintypes

from PySide6.QtCore import (QBuffer, QIODevice, QLockFile, QObject, QRectF, Qt,
                            QTimer, Signal)
from PySide6.QtGui import (
    QColor,
    QFont,
    QFontMetrics,
    QFontDatabase,
    QIcon,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
)
from PySide6.QtWidgets import (
    QApplication,
    QSystemTrayIcon,
    QVBoxLayout,
    QWidget,
)

from pynput import keyboard as kb

# ---------------------------------------------------------------- 路径

if getattr(sys, "frozen", False):
    BASE_DIR = os.path.dirname(os.path.abspath(sys.executable))
    ASSET_DIR = os.path.join(getattr(sys, "_MEIPASS", BASE_DIR), "assets")
    FONT_DIR = os.path.join(getattr(sys, "_MEIPASS", BASE_DIR), "fonts")
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    ASSET_DIR = os.path.join(BASE_DIR, "assets")
    FONT_DIR = os.path.join(BASE_DIR, "fonts")


def _data_dir():
    r"""配置统一放 %LOCALAPPDATA%\Typyboo。
    这样桌面放的副本和文件夹里那份共用同一套配置、同一把单实例锁，
    桌面也不会被 config.json、_cache 这些东西弄脏。"""
    d = os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")),
                     "Typyboo")
    try:
        os.makedirs(d, exist_ok=True)
    except Exception:
        return BASE_DIR
    # 老版本把 config.json 放在程序旁边，搬一次
    old = os.path.join(BASE_DIR, "config.json")
    new = os.path.join(d, "config.json")
    if os.path.exists(old) and not os.path.exists(new):
        try:
            import shutil
            shutil.copyfile(old, new)
        except Exception:
            pass
    return d


DATA_DIR = _data_dir()
CONFIG_PATH = os.path.join(DATA_DIR, "config.json")

# pythonw / --windowed 下没有标准输出，print 会直接抛 AttributeError，
# 这里给个文件兜底，顺便留一份运行日志
if sys.stdout is None or sys.stderr is None:
    try:
        _log = open(os.path.join(DATA_DIR, "run.log"), "a", encoding="utf-8", buffering=1)
    except Exception:
        _log = None
    if sys.stdout is None:
        sys.stdout = _log
    if sys.stderr is None:
        sys.stderr = _log
# 图片目录放在 exe 旁边：压缩包解压后 images/ 里的图直接替换就生效。
# 配置、日志、缓存仍留 LOCALAPPDATA，桌面上不会多出杂文件。
IMAGE_DIR = os.path.join(BASE_DIR, "images")
CACHE_DIR = os.path.join(DATA_DIR, "_cache")


def load_app_font():
    """加载打包进去的鸿蒙字体，返回是否加载成功。"""
    loaded = []
    for weight in ("Regular", "Bold"):
        p = os.path.join(FONT_DIR, "HarmonyOS_Sans_SC_%s.ttf" % weight)
        if os.path.exists(p):
            fid = QFontDatabase.addApplicationFont(p)
            if fid >= 0:
                loaded.append(fid)
    if loaded:
        fams = []
        for fid in loaded:
            fams += QFontDatabase.applicationFontFamilies(fid)
        # 系统里若装了同名字体，addApplicationFont 不会覆盖，仍可用
        return "HarmonyOS Sans SC" in fams
    # 字体文件没打进来时，系统装了也能用
    return "HarmonyOS Sans SC" in QFontDatabase.families()


def default_image(name, cfg=None):
    """默认图路径：优先 exe 旁边的 images/，没有就用打包进去的内置图。"""
    local = os.path.join(IMAGE_DIR, name + ".png")
    if os.path.exists(local):
        return local
    return os.path.join(ASSET_DIR, name + ".png")

# ---------------------------------------------------------------- 配置

SCALES = [("小", 0.70), ("中", 1.00), ("大", 1.30), ("特大", 1.55)]
SHAKES = [("无", 0), ("1 级", 1), ("2 级", 2), ("3 级", 3)]
JELLIES = [("无", 0), ("1 级", 1), ("2 级", 2), ("3 级", 3)]
JELLY_AMP = {0: 0.0, 1: 3.2, 2: 4.8, 3: 6.8}   # 这是落地冲量，除以弹簧角频≈14.8 才是压扁比例
SHAKE_PX = {0: 0.0, 1: 11.0, 2: 17.0, 3: 23.0}

DEFAULT_CONFIG = {
    "x": None,
    "y": None,
    "scale": 1.0,
    "corner": "br",
    "shake": 2,
    "on_top": True,
    "lock_pos": False,
    "show_taskbar": False,
    "autostart": False,
    "show_keys": True,
    "key_fade": 0.8,
    "key_hold": 1.0,
    "key_alpha": 0.9,
    "key_gap": 10,        # 按键条离宠物头顶的显示高度
    "strip_h": 40,        # 键条本身的高矮
    "jelly": 2,
    "auto_contrast": True,
    "max_keys": 5,
    "images": {"basic": None, "left": None, "right": None, "icon": None},
    "patterns": [
        {"key": "?", "path": None},
        {"key": "Enter", "path": None},
        {"key": "⌫", "path": None},
    ],
    "preset": "标准",
    "lang": "zh",       # 界面语言：zh / en / ja
}

MAX_PATTERNS = 20

BASE_PET_H = 190
STRIP_H = 40
KEY_H = 30
KEY_HOLD = 0.7      # 松开后先完整亮着这么久，再开始淡
GAP = 2
PAD = 8

HWND_TOPMOST = -1
HWND_NOTOPMOST = -2
ZBID_UIACCESS = 2
SWP_FLAGS = 0x0001 | 0x0002 | 0x0010      # NOSIZE | NOMOVE | NOACTIVATE


def load_config():
    cfg = dict(DEFAULT_CONFIG)
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            cfg.update(json.load(f))
    except Exception:
        pass
    if not isinstance(cfg.get("images"), dict):
        cfg["images"] = dict(DEFAULT_CONFIG["images"])
    if not isinstance(cfg.get("patterns"), list):
        cfg["patterns"] = [dict(p) for p in DEFAULT_CONFIG["patterns"]]
    else:
        pats = []
        for p in cfg["patterns"][:MAX_PATTERNS]:
            if isinstance(p, dict):
                pats.append({"key": str(p.get("key") or ""),
                             "path": p.get("path") or None})
        cfg["patterns"] = pats
    try:
        cfg["max_keys"] = max(1, min(10, int(cfg.get("max_keys", 5))))
    except Exception:
        cfg["max_keys"] = 5
    try:
        cfg["key_fade"] = max(0.1, min(2.0, float(cfg.get("key_fade", 0.8))))
    except Exception:
        cfg["key_fade"] = 0.8
    try:
        cfg["key_hold"] = max(0.1, min(2.0, float(cfg.get("key_hold", 1.0))))
    except Exception:
        cfg["key_hold"] = 1.0
    try:
        cfg["key_alpha"] = max(0.2, min(1.0, float(cfg.get("key_alpha", 0.9))))
    except Exception:
        cfg["key_alpha"] = 0.9
    cfg["auto_contrast"] = bool(cfg.get("auto_contrast", True))
    try:
        cfg["jelly"] = max(0, min(3, int(cfg.get("jelly", 2))))
    except Exception:
        cfg["jelly"] = 2
    return cfg


def save_config(cfg):
    try:
        os.makedirs(os.path.dirname(CONFIG_PATH), exist_ok=True)
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def shake_px(cfg):
    try:
        lv = int(cfg.get("shake", 2))
    except Exception:
        lv = 2
    return SHAKE_PX.get(lv, 11.0)


# ---------------------------------------------------------------- Win32 置顶

def _user32():
    return ctypes.WinDLL("user32", use_last_error=True)


def raise_topmost(hwnd):
    """重新插到置顶组最上面——别的窗口也置顶时，先插的那个在下面。"""
    try:
        _user32().SetWindowPos(wintypes.HWND(hwnd), wintypes.HWND(HWND_TOPMOST),
                               0, 0, 0, 0, SWP_FLAGS)
    except Exception:
        pass


def drop_topmost(hwnd):
    try:
        _user32().SetWindowPos(wintypes.HWND(hwnd), wintypes.HWND(HWND_NOTOPMOST),
                               0, 0, 0, 0, SWP_FLAGS)
    except Exception:
        pass


def set_band_uiaccess(hwnd):
    """有 UIAccess 就把窗口挪到更高一层（ZBID_UIACCESS），压得住全屏程序。"""
    try:
        u = _user32()
        u.SetWindowBand.argtypes = [wintypes.HWND, wintypes.HWND, wintypes.DWORD]
        u.SetWindowBand.restype = wintypes.BOOL
        return bool(u.SetWindowBand(wintypes.HWND(hwnd), None, ZBID_UIACCESS))
    except Exception:
        return False


# ---------------------------------------------------------------- 保活

GUARD_ARG = "--guard"
STILL_ACTIVE = 259
STOP_FLAG = os.path.join(DATA_DIR, "quit.flag")
WANT_ADMIN = os.path.join(DATA_DIR, "want_admin.flag")
AUTOSTART_ARG = "--autostart"
GUARD_PID_FILE = os.path.join(DATA_DIR, "guard.pid")
MAIN_PATH = os.path.join(DATA_DIR, "main.path")

MAIN_MUTEX = "TypybooMain_Alive_883b"
GUARD_MUTEX = "TypybooGuard_Alive_883b"
GUARD_EXE_NAME = "TypybooGuard.exe"

SYNCHRONIZE = 0x00100000
ERROR_ALREADY_EXISTS = 183
CREATE_NO_WINDOW = 0x08000000

# 主程序自己持有的互斥体，守护靠它判断我还在不在（句柄要留住）
_main_mutex_handle = None
# 独立守护进程对象
_guard_proc = None


def _pid_alive(pid):
    try:
        k = ctypes.WinDLL("kernel32", use_last_error=True)
        k.OpenProcess.restype = wintypes.HANDLE
        h = k.OpenProcess(0x1000, False, pid)
        if not h:
            return False
        try:
            code = wintypes.DWORD()
            if not k.GetExitCodeProcess(h, ctypes.byref(code)):
                return False
            return code.value == STILL_ACTIVE
        finally:
            k.CloseHandle(h)
    except Exception:
        return False


def _self_args():
    """守护拉起的进程用跟当前解释器同一个 python.exe，
    配合 CREATE_NO_WINDOW 就不会弹控制台；
    venv 里的 pythonw.exe 在这个环境下起不来（试过，秒退），别用。"""
    if getattr(sys, "frozen", False):
        return [sys.executable]
    return [sys.executable, os.path.join(BASE_DIR, "main.py")]


def _glog(msg):
    try:
        with open(os.path.join(DATA_DIR, "guard.log"), "a", encoding="utf-8") as f:
            f.write("%s %s\n" % (time.strftime("%H:%M:%S"), msg))
    except Exception:
        pass


def _clean_env():
    """PyInstaller 的 onefile 会在自己身上挂 _MEIPASS / _PYI_* 这些东西。
    守护再拉一个 exe 时如果原样继承，新进程会以为自己是解包子进程，
    用着已经没了的临时目录，启动就崩——测了半天才发现是这个。"""
    env = dict(os.environ)
    for k in list(env):
        if k == "_MEIPASS" or k == "_MEIPASS2" or k.startswith("_PYI"):
            env.pop(k, None)
    return env


def _spawn(args):
    try:
        err = open(os.path.join(DATA_DIR, "spawn.log"), "ab", buffering=0)
    except Exception:
        err = None
    return subprocess.Popen(args, creationflags=0x08000000, close_fds=True,
                            env=_clean_env(),
                            stdin=subprocess.DEVNULL, stdout=err, stderr=err)


def hold_main_mutex():
    """主程序持有这个互斥体；独立守护靠它判断我还活着。
    句柄必须留住，函数返回后不能被 GC 回收掉。"""
    global _main_mutex_handle
    try:
        k = ctypes.WinDLL("kernel32", use_last_error=True)
        k.CreateMutexW.restype = wintypes.HANDLE
        _main_mutex_handle = k.CreateMutexW(None, False, MAIN_MUTEX)
    except Exception:
        pass


def guard_alive():
    """独立守护开着的话，它的互斥体就在。跨权限打不开时退回数进程名。"""
    try:
        k = ctypes.WinDLL("kernel32", use_last_error=True)
        k.OpenMutexW.restype = wintypes.HANDLE
        h = k.OpenMutexW(SYNCHRONIZE, False, GUARD_MUTEX)
        if h:
            k.CloseHandle(h)
            return True
    except Exception:
        pass
    try:
        out = subprocess.run(
            ["tasklist", "/fi", "IMAGENAME eq %s" % GUARD_EXE_NAME, "/nh"],
            capture_output=True, timeout=8, creationflags=CREATE_NO_WINDOW)
        txt = (out.stdout or b"").decode("mbcs", "ignore").lower()
        return GUARD_EXE_NAME.lower() in txt
    except Exception:
        return False


def guard_exe_path():
    """独立守护 exe 跟主程序放一起（桌面/安装目录）。"""
    return os.path.join(BASE_DIR, GUARD_EXE_NAME)


def spawn_guard():
    """拉起独立守护 TypybooGuard.exe。
    进程名跟主程序不同，任务管理器结束 Typyboo.exe 不会连带杀掉它。"""
    global _guard_proc
    g = guard_exe_path()
    if not os.path.isfile(g):
        _glog("guard exe missing: %s" % g)
        return None
    try:
        with open(MAIN_PATH, "w", encoding="utf-8") as f:
            f.write(os.path.abspath(sys.executable))
    except Exception:
        pass
    try:
        _guard_proc = _spawn([g])
        return _guard_proc
    except Exception as e:
        _glog("spawn guard error: %r" % e)
        return None


def ensure_guard():
    """定时器里用：守护不在了就补一个。"""
    if not guard_alive():
        _glog("guard gone, respawning")
        return spawn_guard()
    return _guard_proc


def stop_guard(proc):
    """正常退出：留 quit.flag 让守护自己停，别再把我拉回来。"""
    try:
        with open(STOP_FLAG, "w") as f:
            f.write("1")
    except Exception:
        pass
    try:
        if os.path.exists(GUARD_PID_FILE):
            os.remove(GUARD_PID_FILE)
    except Exception:
        pass


# ---------------------------------------------------------------- 权限

def is_admin():
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def remember_admin():
    try:
        with open(WANT_ADMIN, "w", encoding="utf-8") as f:
            f.write("1")
    except Exception:
        pass


def forget_admin():
    try:
        if os.path.exists(WANT_ADMIN):
            os.remove(WANT_ADMIN)
    except Exception:
        pass


def relaunch_as_admin():
    """以管理员身份重开自己。游戏（尤其是带反作弊、以管理员运行的）
    用的是更高完整性级别，普通权限的低级键盘钩子收不到它的按键。"""
    try:
        if getattr(sys, "frozen", False):
            exe, params = sys.executable, ""
        else:
            exe = sys.executable
            params = '"%s"' % os.path.join(BASE_DIR, "main.py")
        rc = ctypes.windll.shell32.ShellExecuteW(None, "runas", exe, params,
                                                 BASE_DIR, 1)
        return rc > 32
    except Exception:
        return False


# ---------------------------------------------------------------- 开机启动

RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
RUN_NAME = "Typyboo"


def _autostart_cmd():
    if getattr(sys, "frozen", False):
        return '"%s" %s' % (os.path.abspath(sys.executable), AUTOSTART_ARG)
    pyw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
    if not os.path.exists(pyw):
        pyw = sys.executable
    return '"%s" "%s" %s' % (pyw, os.path.join(BASE_DIR, "main.py"), AUTOSTART_ARG)


def set_autostart(on):
    try:
        import winreg
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE)
        try:
            if on:
                winreg.SetValueEx(key, RUN_NAME, 0, winreg.REG_SZ, _autostart_cmd())
            else:
                try:
                    winreg.DeleteValue(key, RUN_NAME)
                except FileNotFoundError:
                    pass
        finally:
            key.Close()
        return True
    except Exception as e:
        print("开机启动设置失败:", e)
        return False


# ---------------------------------------------------------------- 键名映射

def build_key_labels():
    M = {
        "space": "Space", "enter": "Enter", "backspace": "⌫", "tab": "Tab",
        "esc": "Esc", "caps_lock": "Caps", "shift": "Shift", "shift_l": "Shift",
        "shift_r": "Shift", "ctrl": "Ctrl", "ctrl_l": "Ctrl", "ctrl_r": "Ctrl",
        "alt": "Alt", "alt_l": "Alt", "alt_r": "Alt", "alt_gr": "Alt",
        "cmd": "Win", "cmd_l": "Win", "cmd_r": "Win",
        "up": "↑", "down": "↓", "left": "←", "right": "→",
        "delete": "Del", "insert": "Ins", "home": "Home", "end": "End",
        "page_up": "PgUp", "page_down": "PgDn", "print_screen": "PrtSc",
        "num_lock": "Num", "scroll_lock": "ScrLk", "pause": "Pause",
    }
    for n in range(1, 13):
        if getattr(kb.Key, "f%d" % n, None) is not None:
            M["f%d" % n] = "F%d" % n

    out = {}
    for attr, label in M.items():
        k = getattr(kb.Key, attr, None)
        if k is not None:
            out[k] = label
    return out


KEY_LABELS = build_key_labels()

# 两次 press 间隔小于这个值才算系统自动重复（长按）。人手连按同键一般 >100ms，
# 系统自动重复约 30ms，取 60ms 居中。松键事件丢失时靠它把"残留后重按"认成新按下。
REPEAT_GAP = 0.06
# 键按着超过这么久没被 press/repeat 刷新，就当 release 丢了，强制松掉。
STALE_KEY_AFTER = 1.2


# --- 背景明暗的感知曲线 --------------------------------------------------
# 屏幕取到的是 sRGB 亮度（0-255），但人眼看明暗不是线性的：暗部一点点变化就很敏感，
# 亮部要变很多才觉出来。先把 0-255 线性化再按 CIE L* 换算成人眼感知亮度 0-1，
# 然后用 smoothstep 在 [LO, HI] 之间连续过渡。这样从黑到白是一条平滑的 S 曲线，
# 不再是"到 132 就啪一下跳、到 112 又跳回去"的数字阶跃。
CONTRAST_LO = 0.42      # 感知亮度低于这个 → 深背景 → 浅键帽 + 宠物白边
CONTRAST_HI = 0.58      # 高于这个 → 亮背景 → 深键帽


def perceived_lightness(v):
    """sRGB 亮度 0-255 → 人眼感知亮度 0-1（CIE L* / 100）。"""
    c = max(0.0, min(1.0, v / 255.0))
    lin = c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    l = 116.0 * (lin ** (1.0 / 3.0)) - 16.0 if lin > 0.008856 else 903.3 * lin
    return max(0.0, min(1.0, l / 100.0))


def smoothstep(lo, hi, x):
    """两端平缓、中间平滑过渡的 S 曲线，输出 0-1。"""
    if x <= lo:
        return 0.0
    if x >= hi:
        return 1.0
    t = (x - lo) / (hi - lo)
    return t * t * (3.0 - 2.0 * t)


def contrast_of_luma(v):
    """采到的 sRGB 亮度 → 连续对比度 1=亮背景(深键帽) 0=暗背景(浅键帽)。"""
    return smoothstep(CONTRAST_LO, CONTRAST_HI, perceived_lightness(v))


def label_of_key(key):
    """把 pynput 的键对象转成配置里存的键名，录制弹窗和运行时共用一套。"""
    if key in KEY_LABELS:
        return KEY_LABELS[key]
    ch = getattr(key, "char", None)
    if isinstance(ch, str) and ch and ch.isprintable():
        return ch.upper()
    vk = getattr(key, "vk", None)
    if isinstance(vk, int) and 0x60 <= vk <= 0x69:
        return "Num%d" % (vk - 0x60)
    return None


class KeyBridge(QObject):
    """pynput 的钩子跑在别的线程，用信号送回界面线程。"""

    pressed = Signal(str)
    released = Signal(str)
    repeated = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.listener = None
        self.down = set()
        self.pressed_at = {}          # label -> 最近一次 press/repeat 的时间

    def _label(self, key):
        return label_of_key(key)

    def _on_press(self, key):
        label = self._label(key)
        if not label:
            return
        now = time.monotonic()
        if label in self.down:
            # 只有间隔够短才是系统自动重复（长按）。间隔久说明上次 release 丢了、
            # 这是新的一次按下，必须当新键处理，不然这一下被吞、帧停在旧键上。
            if now - self.pressed_at.get(label, 0.0) < REPEAT_GAP:
                self.pressed_at[label] = now
                self.repeated.emit()
                return
            self.down.discard(label)
        self.down.add(label)
        self.pressed_at[label] = now
        self.pressed.emit(label)

    def _on_release(self, key):
        label = self._label(key)
        if not label:
            return
        self.down.discard(label)
        self.pressed_at.pop(label, None)
        self.released.emit(label)

    def sweep(self):
        """清掉 release 丢失后一直卡在 down 里的键，让下次按下能正常 bump。"""
        now = time.monotonic()
        stale = [k for k, t in self.pressed_at.items() if now - t > STALE_KEY_AFTER]
        for k in stale:
            self.down.discard(k)
            self.pressed_at.pop(k, None)
            self.released.emit(k)

    def start(self):
        self.listener = kb.Listener(on_press=self._on_press, on_release=self._on_release)
        self.listener.daemon = True
        self.listener.start()

    def stop(self):
        if self.listener:
            try:
                self.listener.stop()
            except Exception:
                pass
            self.listener = None


# ---------------------------------------------------------------- 图片

def prepare_pixmap(path, cache_name):
    """裁掉透明边再缓存，换图之后不会因为边距不同而跳。失败就原样用。"""
    if not path or not os.path.exists(path):
        return None
    try:
        os.makedirs(CACHE_DIR, exist_ok=True)
        import hashlib
        tag = hashlib.md5(os.path.abspath(path).encode("utf-8")).hexdigest()[:8]
        cache = os.path.join(CACHE_DIR, cache_name + "_" + tag + ".png")
        src_mtime = os.path.getmtime(path)
        if os.path.exists(cache) and os.path.getmtime(cache) >= src_mtime:
            pm = QPixmap(cache)
            if not pm.isNull():
                return pm
        try:
            from PIL import Image
            im = Image.open(path)
            im = im.convert("RGBA")
            box = im.getbbox()
            if box:
                im = im.crop(box)
            im.save(cache)
            pm = QPixmap(cache)
            if not pm.isNull():
                return pm
        except Exception:
            pass
        pm = QPixmap(path)
        return None if pm.isNull() else pm
    except Exception:
        return None


def load_scene(cfg):
    """基本 / 左手 / 右手 + 三张图案。自定义过就用自定义的。"""
    frames = {}
    for name in ("basic", "left", "right"):
        custom = (cfg.get("images") or {}).get(name)
        pm = prepare_pixmap(custom, "img_" + name) if custom else None
        if pm is None:
            pm = prepare_pixmap(default_image(name), "def_" + name)
        if pm is not None:
            frames[name] = pm

    patterns = []
    for i, item in enumerate(cfg.get("patterns") or []):
        custom = item.get("path")
        pm = prepare_pixmap(custom, "pat_%d" % i) if custom else None
        if pm is None and i < 3:
            pm = prepare_pixmap(default_image("pattern%d" % i), "defpat_%d" % i)
        patterns.append(pm)
    return frames, patterns


def outlined(pm, rgb=(255, 255, 255), strength=210, width=3):
    """给宠物图加一圈外描边。深色背景上用白边托住，跟时钟那个思路一样。"""
    if pm is None or pm.isNull():
        return pm
    try:
        from PIL import Image, ImageFilter
        import io as _io

        buf = QBuffer()
        buf.open(QIODevice.WriteOnly)
        pm.save(buf, "PNG")
        im = Image.open(_io.BytesIO(bytes(buf.data()))).convert("RGBA")
        buf.close()

        pad = width * 2
        canvas = Image.new("RGBA", (im.width + pad * 2, im.height + pad * 2), (0, 0, 0, 0))
        canvas.paste(im, (pad, pad), im)

        alpha = canvas.split()[-1]
        grown = alpha.filter(ImageFilter.MaxFilter(width * 2 + 1))
        color = Image.new("RGBA", canvas.size, rgb + (strength,))
        color.putalpha(grown)
        out = Image.alpha_composite(color, canvas)

        ob = _io.BytesIO()
        out.save(ob, "PNG")
        pm2 = QPixmap()
        pm2.loadFromData(ob.getvalue(), "PNG")
        return pm2 if not pm2.isNull() else pm
    except Exception:
        return pm


def _square(pm):
    """补成正方形，图标才不会被拉扁或留白不对称。"""
    if pm is None or pm.isNull():
        return pm
    side = max(pm.width(), pm.height())
    canvas = QPixmap(side, side)
    canvas.fill(Qt.transparent)
    p = QPainter(canvas)
    p.drawPixmap((side - pm.width()) // 2, (side - pm.height()) // 2, pm)
    p.end()
    return canvas


def build_app_icon(cfg, frames=None):
    path = (cfg.get("images") or {}).get("icon")
    pm = prepare_pixmap(path, "img_icon") if path else None
    if pm is None:
        icon_local = os.path.join(IMAGE_DIR, "icon.png")
        icon_src = icon_local if os.path.exists(icon_local) else os.path.join(ASSET_DIR, "app.ico")
        pm = prepare_pixmap(icon_src, "app_ico")
    if pm is None or pm.isNull():
        if frames:
            pm = frames.get("basic")
        if pm is None:
            return QIcon()
    pm = _square(pm)
    ic = QIcon()
    for s in (16, 20, 24, 32, 40, 48, 64, 96, 128, 256):
        ic.addPixmap(pm.scaled(s, s, Qt.KeepAspectRatio, Qt.SmoothTransformation))
    return ic


# ---------------------------------------------------------------- 宠物画布

class PetCanvas(QWidget):
    """画角色，顺带算跳跃：按下去给向上的初速度，重力拉回来。"""

    GRAVITY = 4200.0
    DRIFT_X = 14.0
    DRIFT_Y = 9.0

    def __init__(self, cfg, parent=None):
        super().__init__(parent)
        self.cfg = cfg
        self.scale = 1.0
        self.frames = {}
        self.patterns = []
        self.energy = 0.0
        self.last_key = 0.0
        self.t0 = time.monotonic()
        self.jy = 0.0
        self.jv = 0.0
        self.squash = 1.0
        self.sqv = 0.0
        self.sqa = 0.0
        self.frame_name = "basic"
        self.override = None
        self.override_until = 0.0
        self.idle_v = 1.0
        self.key_count = 0
        self.held = False
        self._stale_release = False
        self._cached = {}
        self.white = {}
        self.contrast = 1.0         # 连续：1=亮背景(原图) 0=暗背景(白边渐显)
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)

    def set_scene(self, frames, patterns):
        self.frames = frames
        self.patterns = patterns
        self._cached.clear()
        # 深色背景时用白边版，一次性生成好，画的时候只多挑一张图
        self.white = {}
        for k, v in frames.items():
            self.white[k] = outlined(v)

    def bump(self):
        now = time.monotonic()
        self.energy = 1.0
        self.last_key = now
        self.key_count += 1
        self.held = True
        # 按下的这一刻就把帧切过去，别等下一个 tick 的 16ms。
        # tick 里也会算，但 paint 要是抢在 tick 前面就画成上一颗键的脸了。
        if self.cfg.get("anim", True):
            self.frame_name = "right" if (self.key_count - 1) % 2 else "left"
        h = shake_px(self.cfg) * self.scale
        if h <= 0.1:
            return
        v = -math.sqrt(2.0 * self.GRAVITY * h)
        # 不管在不在空中，都按回地面重新蹬一下：
        # 之前是在空中叠速度，手一快就悬在半空不上不下
        self.jy = 0.0
        self.jv = v
        self.squash = 1.0
        self.sqv = 0.0
        self.sqa = 0.0

    def release(self):
        """所有键都松开了，从这一刻起才开始算回待机的计时。"""
        self.held = False
        self.last_key = time.monotonic()

    def flash_pattern(self, index):
        if 0 <= index < len(self.patterns) and self.patterns[index] is not None:
            self.override = self.patterns[index]
            self.override_until = time.monotonic() + 1.3

    def tick(self, dt):
        now0 = time.monotonic()
        if self.cfg.get("anim", True):
            age = now0 - self.last_key
            self.energy = max(0.0, 1.0 - age / 0.35)
        else:
            self.energy = 0.0

        # 兜底：松键事件偶尔会丢（切窗口、游戏抢焦点），held 会卡住不回待机。
        # 太久没新按键就当已经松开，保证一定回到待机帧。
        if self.held and (now0 - self.last_key) > 1.0:
            self.held = False
            self._stale_release = True

        if self.jv != 0.0 or self.jy < 0.0:
            self.jy += self.jv * dt + 0.5 * self.GRAVITY * dt * dt
            self.jv += self.GRAVITY * dt
            if self.jy >= 0.0:
                if self.jv > 40:
                    # 落地给一个压缩冲量，剩下的交给弹簧来回弹
                    amp = JELLY_AMP.get(int(self.cfg.get("jelly", 2)), 4.8)
                    self.sqv = -amp * min(1.0, self.jv / 380.0)
                self.jy = 0.0
                self.jv = 0.0

        # 果冻回弹：欠阻尼弹簧，压下去过冲几次再收住
        self.sqa = -220.0 * (self.squash - 1.0) - 13.0 * self.sqv
        self.sqv += self.sqa * dt
        self.squash += self.sqv * dt
        self.squash = max(0.55, min(1.45, self.squash))

        target_idle = max(0.0, 1.0 - self.energy * 1.7)
        self.idle_v += (target_idle - self.idle_v) * (1.0 - math.exp(-4.5 * dt))

        now = now0
        age = now - self.last_key
        if not self.cfg.get("anim", True):
            self.frame_name = "basic"
        elif self.held:
            # 手还按着就一直显示这张打字的脸，别自己回待机
            self.frame_name = "right" if (self.key_count - 1) % 2 else "left"
        elif age > 0.72:
            self.frame_name = "basic"
        elif age <= 0.28:
            # 左右手每按一下交替
            self.frame_name = "right" if (self.key_count - 1) % 2 else "left"
        # 0.28 ～ 0.72 秒这一段故意什么都不做：
        # 停在按完最后一下的那张脸上，停住看一眼，再回待机
        self.update()

    def current_pixmap(self):
        now = time.monotonic()
        if self.override is not None:
            if now < self.override_until:
                return self.override
            self.override = None
        pm = self.frames.get(self.frame_name)
        if pm is None:
            pm = self.frames.get("basic")
        if pm is None and self.frames:
            pm = next(iter(self.frames.values()))
        return pm

    def pixmap_for(self, pm):
        if pm is None:
            return None
        h = max(1, int(BASE_PET_H * self.scale))
        w = max(1, int(pm.width() * h / pm.height()))
        key = (id(pm), w, h)
        if key not in self._cached:
            self._cached[key] = pm.scaled(w, h, Qt.KeepAspectRatio,
                                          Qt.SmoothTransformation)
        return self._cached[key]

    def paintEvent(self, ev):
        name = self.current_pixmap()
        pm = self.pixmap_for(name)
        if pm is None:
            return
        # 白边强度 = 1 - 对比度：深背景白边全显、亮背景全隐，中间连续过渡。
        # 白边图比原图大一圈（outlined 加了 padding），按中心对齐叠在原图上。
        white_pm = self.white.get(name)
        edge_alpha = 1.0 - max(0.0, min(1.0, self.contrast))
        p = QPainter(self)
        p.setRenderHint(QPainter.SmoothPixmapTransform, True)

        now = time.monotonic()
        e = self.energy
        t = now - self.t0
        bob = math.sin(t * 7.0) * 2.2 * e
        bob += math.sin(t * 1.3) * 1.1 * (1 - e)
        sway = math.sin(t * 3.4) * 1.8 * e
        zoom = 1.0 + 0.015 * e

        # 待机漂游：两条慢正弦叠着，像空气里的灰、水里的鱼，来回荡但不规律
        idle = self.idle_v
        dx = (math.sin(t * 0.52) * 0.60 + math.sin(t * 1.27 + 1.9) * 0.40) * self.DRIFT_X * idle
        dy = (math.sin(t * 0.44 + 0.8) * 0.60 + math.sin(t * 1.10 + 2.2) * 0.40) * self.DRIFT_Y * idle

        # 往上冲的时候纵向拉长一点，落地再压扁，才有“弹”的感觉
        stretch = 1.0 + (min(0.075, -self.jv / 4600.0) if self.jv < 0 else 0.0)

        # 亚像素：尺寸给一丝丝看不出的扰动。不加这个，Qt 会把绘制框对齐到整像素，
        # 慢速漂移就变成“十几帧才跳一格”，看着一格一格蹭。
        sub = 1.0 + 0.0045 * math.sin(t * 2.3 + 0.7)
        w = pm.width() * zoom * sub
        h = pm.height() * zoom * sub * self.squash * stretch
        x = (self.width() - w) / 2 + sway + dx
        y = self.height() - h - 4 - self.DRIFT_Y + self.jy + bob + dy
        if white_pm is not None and edge_alpha > 0.01 and not white_pm.isNull():
            # 白边图按同样的缩放比画，中心跟原图对齐，只让描边那圈露出来
            scale = h / pm.height() if pm.height() else 1.0
            ww = white_pm.width() * scale * sub
            wh = white_pm.height() * scale * sub * self.squash * stretch
            cx, cy = x + w / 2.0, y + h / 2.0
            p.setOpacity(edge_alpha)
            p.drawPixmap(QRectF(cx - ww / 2.0, cy - wh / 2.0, ww, wh),
                         white_pm, QRectF(white_pm.rect()))
            p.setOpacity(1.0)
        p.drawPixmap(QRectF(x, y, w, h), pm, QRectF(pm.rect()))
        p.end()


# ---------------------------------------------------------------- 按键条

class KeyItem:
    __slots__ = ("label", "down", "up", "x", "target_x", "alpha", "hot", "init",
                 "fade_start")

    def __init__(self, label, now):
        self.label = label
        self.down = now
        self.up = None
        self.x = 0.0
        self.target_x = 0.0
        self.alpha = 0.0
        self.hot = 0.0
        self.init = False
        self.fade_start = None


class KeyStrip(QWidget):
    """宠物下面那一排：按过的键，新的从右边挤进来。"""

    def __init__(self, cfg, scale=1.0, parent=None):
        super().__init__(parent)
        self.cfg = cfg
        self.scale = scale
        self.win = parent
        self.items = []
        self.visible_items = []
        self.align_right = True
        self._fading = None
        self._next_at = 0.0
        self.contrast = 1.0         # 连续：1=亮背景(深键帽) 0=暗背景(浅键帽+白边)
        self._contrast_target = 1.0
        self._bg_luma = None
        self.down = {}

        self.bg_timer = QTimer(self)
        self.bg_timer.setInterval(700)
        self.bg_timer.timeout.connect(self.sample_background)
        self.bg_timer.start()
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self._build_font()

    def _build_font(self):
        # 键帽尺寸固定 40px 高，不跟宠物一起缩放
        f = QFont("HarmonyOS Sans SC")
        f.setPixelSize(14)
        f.setBold(True)
        self.font = f
        self.fm = QFontMetrics(f)
        # 字体引擎第一次量字要半秒多（实测 566ms），这次开销放在启动时付掉。
        # 不预热的话，程序跑起来第一次按键（尤其第一次按删除）会明显卡一下。
        for probe in ("A", "⌫", "Enter", "Shift", "←"):
            self.fm.horizontalAdvance(probe)

    def set_align(self, right):
        if bool(right) != self.align_right:
            self.align_right = bool(right)
            for it in self.items:
                it.init = False
            self.update()

    def key_down(self, label):
        now = time.monotonic()
        it = self.down.get(label)
        if it is not None:
            it.hot = 1.0
            return
        it = KeyItem(label, now)
        it.hot = 1.0
        self.down[label] = it
        self.items.append(it)
        limit = max(1, min(10, int(self.cfg.get("max_keys", 5))))
        while len(self.items) > limit:
            self.items.pop(0)
        self.update()

    def key_up(self, label):
        it = self.down.pop(label, None)
        if it is not None:
            it.up = time.monotonic()
            self.update()

    def release_all(self):
        """兜底：松键事件丢了（切窗口/游戏抢焦点）时，把所有还亮着的键帽放掉。
        不清的话它会一直停在蓝色按下状态，非得再按一遍同一颗键才消。"""
        now = time.monotonic()
        changed = False
        for it in self.down.values():
            if it.up is None:
                it.up = now
                changed = True
        self.down.clear()
        if changed:
            self.update()

    def key_h(self):
        return KEY_H

    def item_w(self, it):
        return max(36, self.fm.horizontalAdvance(it.label) + 18)

    def tick(self, dt=1 / 60.0):
        now = time.monotonic()
        # 对比度逐帧平滑追目标：约 0.4 秒到位，背景渐变时键帽颜色跟着慢慢变，
        # 不会"啪"一下跳。差值很小就停，省得一直重绘。
        d = self._contrast_target - self.contrast
        if abs(d) > 0.002:
            self.contrast += d * (1.0 - math.exp(-9.0 * dt))
            self.update()
            canvas = getattr(self.win, "canvas", None)
            if canvas is not None:
                canvas.contrast = self.contrast
                canvas.update()
        else:
            self.contrast = self._contrast_target
        if not self.items:
            return
        fade = max(0.1, min(2.0, float(self.cfg.get("key_fade", 0.8))))
        hold = max(0.1, min(2.0, float(self.cfg.get("key_hold", 1.0))))

        n0 = len(self.items)

        # 正在淡的那颗要是已经被删了，指针清掉
        if self._fading is not None and self._fading not in self.items:
            self._fading = None

        # 没人在淡出，就到点放行队列里最早松手的那颗。
        # 每颗松手后先停留 hold 秒再淡；第一颗以前因为 _next_at 初始为 0
        # 被立刻放行、跳过停留，看起来一按就消失。
        if self._fading is None:
            for it in self.items:
                if it.up is not None and it.fade_start is None:
                    if now >= max(self._next_at, it.up + hold):
                        it.fade_start = now
                        self._fading = it
                    break

        # 这颗淡完了，隔 hold 秒再放下一颗
        if self._fading is not None and now - self._fading.fade_start >= fade:
            self._fading = None
            self._next_at = now + hold

        # 淡完的从队列里拿掉
        keep = []
        for it in self.items:
            if it.fade_start is not None and now - it.fade_start >= fade:
                continue
            keep.append(it)
        self.items = keep
        if self._fading is not None and self._fading not in self.items:
            self._fading = None

        gap = 5
        visible = []
        if self.align_right:
            edge = self.width() - PAD
            for it in reversed(self.items):
                w = self.item_w(it)
                tx = edge - w
                if tx < -w * 0.6:
                    break
                if not it.init:
                    it.x = tx + 30
                    it.init = True
                it.target_x = tx
                edge = tx - gap
                visible.append(it)
            visible.reverse()
        else:
            # 左对齐：新的贴左边，旧的往右推
            edge = PAD
            for it in reversed(self.items):
                w = self.item_w(it)
                tx = edge
                if tx + w > self.width() + w * 0.6:
                    break
                if not it.init:
                    it.x = tx - 30
                    it.init = True
                it.target_x = tx
                edge = tx + w + gap
                visible.append(it)
            visible.reverse()
        self.visible_items = visible

        kx = 1.0 - math.exp(-18.0 * dt)
        ka = 1.0 - math.exp(-13.0 * dt)
        kh = math.exp(-7.0 * dt)

        for it in self.items:
            it.x += (it.target_x - it.x) * kx
            if it.fade_start is not None:
                # 轮到它了：按时间直接算透明度，匀速、每帧都在变
                it.alpha = max(0.0, 1.0 - (now - it.fade_start) / fade)
            else:
                # 还亮着（排队中）或刚冒出来，走平滑淡入
                it.alpha += (1.0 - it.alpha) * ka
            it.hot = 1.0 if it.up is None else it.hot * kh
        # 之前只在变化超过阈值时才重绘，淡出时每帧只变千分之几，
        # 于是隔好几帧才刷一次，看着就是一顿一顿的。有条目就老老实实每帧画。
        if self.items or len(self.items) != n0:
            self.update()

    # --- 背景亮度（照 screen-clock 那套思路，抓小块算 luma）
    def _luma_of_img(self, x, y, w, h):
        try:
            shot = QApplication.primaryScreen().grabWindow(0, int(x), int(y), int(w), int(h))
            img = shot.toImage()
            if img.isNull():
                return None
            return self._luma_of(img, 0, 0, img.width(), img.height())
        except Exception:
            return None

    def _luma_of(self, img, x, y, w, h):
        """在一块已经抓好的屏幕图里算区域平均亮度。"""
        try:
            dpr = img.devicePixelRatio() or 1.0
            x = int(x * dpr)
            y = int(y * dpr)
            w = max(1, int(w * dpr))
            h = max(1, int(h * dpr))
            x = max(0, min(x, img.width() - 1))
            y = max(0, min(y, img.height() - 1))
            total = 0
            n = 0
            for yy in range(y, min(y + h, img.height()), 2):
                for xx in range(x, min(x + w, img.width()), 2):
                    c = img.pixelColor(xx, yy)
                    total += (c.red() * 299 + c.green() * 587 + c.blue() * 114) // 1000
                    n += 1
            return total / max(n, 1) if n else None
        except Exception:
            return None

    def sample_background(self):
        """采按键条紧挨着的窗口外侧背景，决定键帽用深色还是浅色。
        键帽在头顶就采宠物头顶上方，在脚下就采脚下；不再看宠物左右两边。"""
        if not self.cfg.get("auto_contrast", True):
            self._contrast_target = 1.0
            return
        try:
            scr = QApplication.primaryScreen().availableGeometry()
            sg = self.geometry()
            sx = self.win.x() + sg.left()
            sy = self.win.y() + sg.top()
            sw = sg.width()
            # 采窗口外沿，避开自己画的键帽：头顶就往上，脚下就往下
            y = sy - 14 if self.win.strip_on_top else sy + sg.height() + 2
            cx = sx + sw // 2
            pts = [(cx - 42, y, 14, 12), (cx - 14, y, 14, 12),
                   (cx + 14, y, 14, 12), (cx + 42, y, 14, 12)]
            vals = []
            for x, y, w, h in pts:
                x = max(scr.left(), x)
                y = max(scr.top(), y)
                if x + w > scr.right() or y + h > scr.bottom():
                    continue
                v = self._luma_of_img(x, y, w, h)
                if v is not None:
                    vals.append(v)
            if not vals:
                return
            vals.sort()
            luma = vals[len(vals) // 2]

            # 小波动先抖掉：亮度差不到 8 就当没变，免得鼠标一动就微微浮动
            if self._bg_luma is not None and abs(luma - self._bg_luma) < 8:
                return
            self._bg_luma = luma
            # 感知曲线算出连续目标（不是 0/1 跳变），剩下的交给 tick 逐帧平滑追过去
            self._contrast_target = contrast_of_luma(luma)
        except Exception:
            pass

    def paintEvent(self, ev):
        if not self.visible_items:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        h = self.key_h()
        y = (self.height() - h) / 2
        alpha_k = max(0.2, min(1.0, float(self.cfg.get("key_alpha", 0.9))))
        # 底色可以半透明，字不行 —— 半透明时字衰减得慢一些，不然糊成一团看不出来
        alpha_t = max(0.78, alpha_k ** 0.45)
        t = max(0.0, min(1.0, self.contrast))    # 1=亮背景(深键帽) 0=暗背景(浅键帽)
        lerp = lambda a, b: a + (b - a) * t      # 暗背景色 → 亮背景色
        for it in self.visible_items:
            a = max(0.0, min(1.0, it.alpha)) * alpha_k
            at = max(0.0, min(1.0, it.alpha)) * alpha_t
            if a <= 0.02:
                continue
            w = self.item_w(it)
            hot = it.hot
            lift = -1.0 * hot * self.scale
            rect = QRectF(it.x, y + lift, w, h)
            r = h * 0.28
            path = QPainterPath()
            path.addRoundedRect(rect, r, r)

            # 两套配色按感知对比度连续插值，中间灰背景就是中间色，不再二选一跳变
            base = QColor(int(lerp(247, 24)), int(lerp(250, 28)), int(lerp(251, 34)))
            txt0 = QColor(int(lerp(26, 238)), int(lerp(31, 245)), int(lerp(36, 248)))
            edge_a = int(lerp(26, 30) * a + lerp(60, 80) * a * hot)
            edge = QColor(int(lerp(16, 255)), int(lerp(22, 255)),
                          int(lerp(26, 255)), edge_a)

            hotc = QColor(0, 120, 215)   # Win10 蓝 #0078D7
            bg = QColor(
                int(base.red() + (hotc.red() - base.red()) * hot),
                int(base.green() + (hotc.green() - base.green()) * hot),
                int(base.blue() + (hotc.blue() - base.blue()) * hot),
            )
            bg.setAlphaF(0.94 * a)
            p.setPen(Qt.NoPen)
            p.setBrush(bg)
            p.drawPath(path)

            p.setPen(QPen(edge, 1.0))
            p.setBrush(Qt.NoBrush)
            p.drawPath(path)

            txt = QColor(
                int(txt0.red() + (255 - txt0.red()) * hot),
                int(txt0.green() + (255 - txt0.green()) * hot),
                int(txt0.blue() + (255 - txt0.blue()) * hot),
            )
            txt.setAlphaF(at)
            p.setFont(self.font)
            # 字加一圈反色细边，浅底深字就给白边、深底白字就给黑边，
            # 这样背景再怎么花字也不会糊
            edge_txt = QColor(int(lerp(255, 0)), int(lerp(255, 0)),
                              int(lerp(255, 0)), int(115 * at))
            p.setPen(edge_txt)
            for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                p.drawText(rect.translated(dx, dy), Qt.AlignCenter, it.label)
            p.setPen(txt)
            p.drawText(rect, Qt.AlignCenter, it.label)
        p.end()


# ---------------------------------------------------------------- 主窗口

class PetWindow(QWidget):
    def __init__(self, cfg):
        super().__init__(None)
        self.cfg = cfg
        self.scale = float(cfg.get("scale") or 1.0)
        self.show_keys = bool(cfg.get("show_keys", True))
        self._drag = None
        self._band_ok = False
        self._last_tick = time.monotonic()
        self.settings = None
        self.tray = None

        self.setWindowFlags(
            Qt.FramelessWindowHint
            | Qt.WindowStaysOnTopHint
            | Qt.Tool
            | Qt.WindowDoesNotAcceptFocus
        )
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self.setWindowTitle("Typyboo")

        self.canvas = PetCanvas(cfg, self)
        self.canvas.scale = self.scale        # 不跟着走的话，选了「小」启动还是画大号
        self.strip = KeyStrip(cfg, self.scale, self)

        self.strip_on_top = False
        self.lay = QVBoxLayout(self)
        self.lay.setContentsMargins(PAD, 0, PAD, 0)
        self.lay.setSpacing(GAP)

        self._order_widgets(False)

        self.bridge = KeyBridge(self)
        self.bridge.pressed.connect(self.on_key_down)
        self.bridge.released.connect(self.on_key_up)
        self.bridge.repeated.connect(self.on_key_repeat)

        self.reload_images()
        self.relayout()
        self.restore_pos()

        self.timer = QTimer(self)
        self.timer.setInterval(16)
        self.timer.timeout.connect(self.on_tick)
        self.timer.start()

        self.watch = QTimer(self)
        self.watch.setInterval(1600)
        self.watch.timeout.connect(self.keep_on_top)
        self.watch.start()

        self.apply_icon()

    # --- 图标
    def apply_icon(self):
        ic = build_app_icon(self.cfg, self.canvas.frames)
        if ic.isNull():
            return
        self.setWindowIcon(ic)
        QApplication.setWindowIcon(ic)
        if self.tray is not None:
            self.tray.setIcon(ic)

    # --- 图像
    def reload_images(self):
        frames, patterns = load_scene(self.cfg)
        self.canvas.set_scene(frames, patterns)

    # --- 布局顺序（按键条在上还是在下）
    def _order_widgets(self, keys_on_top):
        self.lay.removeWidget(self.canvas)
        self.lay.removeWidget(self.strip)
        # 宠物贴着它所在的那一侧：左半屏贴左，右半屏贴右，不居中
        side = Qt.AlignRight if self.strip.align_right else Qt.AlignLeft
        if keys_on_top:
            self.lay.addWidget(self.strip)
            self.lay.addWidget(self.canvas, 0, side | Qt.AlignTop)
        else:
            self.lay.addWidget(self.canvas, 0, side | Qt.AlignTop)
            self.lay.addWidget(self.strip)

    def update_align(self):
        """键帽朝屏幕边缘那侧吐：在左半屏就左对齐（新的贴左、旧的往右推），
        在右半屏就右对齐（新的贴右、旧的往左推）。宠物也跟着贴同一边。"""
        scr = QApplication.primaryScreen().availableGeometry()
        cx = self.x() + self.canvas.geometry().center().x()   # 宠物中心，不是窗口中心
        right = cx >= scr.center().x()
        if right != self.strip.align_right:
            self.strip.set_align(right)
            self._order_widgets(self.strip_on_top)
            self.lay.activate()

    def update_strip_side(self):
        """宠物脚下不够 50px 就把键帽挪到头顶；拖回屏幕中间再放回脚下。
        切换时保持宠物底边不动，不然看着像被拽了一下。"""
        if not self.isVisible():
            return
        scr = QApplication.primaryScreen().availableGeometry()
        # 用宠物自己的上下边缘来算，不用窗口边缘（窗口里本来就含按键条，量出来会飘）
        cg = self.canvas.geometry()
        pet_top = self.y() + cg.top()
        pet_bottom = self.y() + cg.bottom() + 1
        below = scr.bottom() - pet_bottom + 1      # 到任务栏顶部
        above = pet_top - scr.top()
        need = int(self.cfg.get("strip_h", STRIP_H)) + GAP + 6   # 放下方键帽最起码要这么高
        # 切换时宠物边缘不动，所以这个判据是稳的，不需要滞回
        want = below < need and above >= need
        if want == self.strip_on_top:
            return
        self.update_align()
        bottom_before = self.y() + self.canvas.geometry().bottom()
        self.strip_on_top = want
        self._order_widgets(want)
        self.lay.activate()
        bottom_after = self.y() + self.canvas.geometry().bottom()
        dy = int(bottom_before - bottom_after)
        if dy:
            self.move(self.x(), self.y() + dy)

    # --- 尺寸
    def relayout(self, move=False, keep_center=True):
        self.strip.setVisible(self.show_keys)
        base = self.canvas.frames.get("basic")
        if base is None and self.canvas.frames:
            base = next(iter(self.canvas.frames.values()))
        pm = self.canvas.pixmap_for(base)
        if pm is None:
            return
        dy = int(self.canvas.DRIFT_Y)
        # 头顶留白：跳到最高点时 stretch 会把 h 拉长约 10%，再加上 bob / 漂游的偏移，
        # 画布上方不留够就会把头截掉。只加画布高度，宠物脚底那条线不动。
        headroom = int(pm.height() * 0.10) + int(self.cfg.get("key_gap", 10))
        pet_h = pm.height() + headroom + int(shake_px(self.cfg) * self.scale) + dy + 4
        canvas_w = pm.width() + int(self.canvas.DRIFT_X) * 2 + 8

        # 窗口要比宠物宽：键帽数量多的时候，凭宠物宽度会把后面的截掉
        try:
            n = max(1, min(10, int(self.cfg.get("max_keys", 5))))
        except Exception:
            n = 5
        need_w = 45 * n + 16
        cw = max(canvas_w, need_w)

        strip_h = int(self.cfg.get("strip_h", STRIP_H))
        sh = strip_h if self.show_keys else 0
        self.canvas.setFixedSize(canvas_w, pet_h)
        self.strip.setFixedHeight(strip_h)

        old_x = self.x()
        old_right = self.x() + self.width()
        old_h = self.height()
        visible = self.isVisible()

        new_h = pet_h + (GAP + sh if sh else 0)
        self.setFixedSize(cw + PAD * 2, new_h)

        if visible:
            # 窗口长高多少就往上挪多少：宠物贴着的那条边不动，
            # 多出来的高度全变成头顶空间，按键条看着就像被抬高了。
            scr = QApplication.primaryScreen().availableGeometry()
            is_right = (old_x + old_right) // 2 >= scr.center().x()
            nx = (old_right - self.width()) if is_right else old_x
            nx = max(scr.left(), min(nx, scr.right() - self.width() + 1))
            ny = max(scr.top() - 4, self.y() - (new_h - old_h))
            self.move(int(nx), int(ny))
        if move:
            self.save_pos()

    def apply_settings(self):
        """设置面板改了任何东西都走这里，统一重排。"""
        self.scale = float(self.cfg.get("scale") or 1.0)
        self.show_keys = bool(self.cfg.get("show_keys", True))
        self.canvas.scale = self.scale
        self.canvas.cfg = self.cfg
        self.strip.scale = self.scale
        self.strip.cfg = self.cfg
        self.strip._build_font()
        self.relayout()
        self.apply_flags()
        if (self.cfg.get("corner") or "br") != "custom":
            self.restore_pos()
        self.update_align()
        self.update_strip_side()
        self.save_pos()

    def commit_settings(self):
        """任何入口改完 cfg 都走这里：落盘 + 重排 + 同步面板 + 刷新菜单勾。"""
        save_config(self.cfg)
        self.apply_settings()
        if self.settings is not None:
            self.settings.sync_all()
        if self.tray is not None and hasattr(self.tray, "_refresh"):
            self.tray._refresh()

    # --- 键盘
    def on_key_down(self, label):
        self.strip.key_down(label)
        self.canvas.bump()
        hit = False
        for i, item in enumerate(self.cfg.get("patterns") or []):
            if item.get("key") and item.get("key") == label:
                self.canvas.flash_pattern(i)
                hit = True
                break
        if not hit:
            # 这颗键没绑图案：把上一颗图案键（比如退格）闪出的覆盖帧清掉。
            # 不然按退格闪出图案后紧接着按空格，脸上一直还是退格的图案，
            # 要等 1.3 秒覆盖自己过期才切回打字帧，看着就是"帧跟不上按键"。
            self.canvas.override = None
            self.canvas.override_until = 0.0

    def on_key_up(self, label):
        self.strip.key_up(label)
        if not self.bridge.down:
            self.canvas.release()

    def on_key_repeat(self):
        """长按的自动重复：把最后按键时间往后推，别被兜底误判成松键丢失。"""
        self.canvas.last_key = time.monotonic()

    def on_tick(self):
        now = time.monotonic()
        dt = min(0.1, max(0.001, now - self._last_tick))
        self._last_tick = now
        self.canvas.tick(dt)
        # 清掉 release 丢失后卡在钩子里的键：否则下次按同一颗会被当长按吞掉，
        # 帧就停在旧键上。sweep 会发 released，顺带把键帽放掉。
        self.bridge.sweep()
        # 宠物那边兜底强制松开过：按键条里还亮着的键帽也一起放掉，
        # 不然它会一直卡在按下状态，得再按一遍同一颗才消。
        if getattr(self.canvas, "_stale_release", False):
            self.canvas._stale_release = False
            self.bridge.down.clear()
            self.bridge.pressed_at.clear()
            self.strip.release_all()
        self.strip.tick(dt)

    # --- 鼠标
    def mousePressEvent(self, ev):
        if self.cfg.get("lock_pos"):
            return
        if ev.button() == Qt.LeftButton:
            self._drag = ev.globalPosition().toPoint() - self.frameGeometry().topLeft()
            self.watch.stop()      # 拖的时候别每 1.6 秒来一次置顶插队
            ev.accept()

    def mouseMoveEvent(self, ev):
        if self._drag is not None and ev.buttons() & Qt.LeftButton:
            self.move(ev.globalPosition().toPoint() - self._drag)
            ev.accept()

    def mouseReleaseEvent(self, ev):
        if self._drag is not None:
            self._drag = None
            self.cfg["corner"] = "custom"
            self.update_align()
            self.update_strip_side()
            self.save_pos()
            self.watch.start()
            if self.settings is not None:
                self.settings.sync_all()
            ev.accept()

    def contextMenuEvent(self, ev):
        from app_menu import build_pet_menu
        self.watch.stop()
        try:
            build_pet_menu(self).exec(ev.globalPos())
        finally:
            self.watch.start()

    # --- 设置
    def open_settings(self):
        if self.settings is None:
            from ui_settings import SettingsWindow
            self.settings = SettingsWindow(self)
        self.settings.sync_all()
        self.settings.show()
        self.settings.raise_()
        self.settings.activateWindow()

    # --- 窗口标志
    def apply_flags(self):
        on = bool(self.cfg.get("on_top", True))
        flags = self.windowFlags()
        flags &= ~Qt.WindowStaysOnTopHint
        flags &= ~Qt.WindowTransparentForInput
        flags &= ~Qt.Tool
        if on:
            flags |= Qt.WindowStaysOnTopHint
        if self.cfg.get("lock_pos"):
            flags |= Qt.WindowTransparentForInput
        flags |= Qt.Tool   # 桌宠不在任务栏占图标

        # WA_TransparentForMouseEvents 还开着时，setWindowFlags 去掉
        # WindowTransparentForInput 不生效，穿透关不掉——先清属性再改标志
        self.setAttribute(Qt.WA_TransparentForMouseEvents,
                           bool(self.cfg.get("lock_pos")))

        if flags != self.windowFlags():
            self.setWindowFlags(flags)
            self.show()

        hwnd = int(self.winId())
        if on:
            raise_topmost(hwnd)
            self._band_ok = set_band_uiaccess(hwnd)
        else:
            drop_topmost(hwnd)
            self._band_ok = False

    def keep_on_top(self):
        if not bool(self.cfg.get("on_top", True)):
            return
        try:
            hwnd = int(self.winId())
            if not _user32().IsWindowVisible(wintypes.HWND(hwnd)):
                self.show()
            raise_topmost(hwnd)
        except Exception:
            pass

    # --- 位置
    def place_corner(self, corner):
        s = QApplication.primaryScreen().availableGeometry()
        w, h = self.width(), self.height()
        mx, my = 28, 24
        if corner == "bl":
            x, y = s.left() + mx, s.bottom() - h - my + 1
        elif corner == "tr":
            x, y = s.right() - w - mx + 1, s.top() + my
        elif corner == "tl":
            x, y = s.left() + mx, s.top() + my
        else:
            corner = "br"
            x, y = s.right() - w - mx + 1, s.bottom() - h - my + 1
        self.cfg["corner"] = corner
        self.move(int(x), int(y))
        self.update_strip_side()
        self.save_pos()

    def restore_pos(self):
        corner = self.cfg.get("corner") or "br"
        if corner == "custom":
            x, y = self.cfg.get("x"), self.cfg.get("y")
            s = QApplication.primaryScreen().availableGeometry()
            if isinstance(x, int) and isinstance(y, int):
                y = max(s.top() - 4, min(y, s.bottom() - self.height() + 1))
                x = max(s.left() - 4, min(x, s.right() - self.width() + 1))
                self.move(x, y)
                return
        self.place_corner(corner)

    def save_pos(self):
        self.cfg["x"] = self.x()
        self.cfg["y"] = self.y()
        self.cfg["scale"] = self.scale
        save_config(self.cfg)


# ---------------------------------------------------------------- 托盘

def make_tray(win):
    icon = build_app_icon(win.cfg, win.canvas.frames)
    tray = QSystemTrayIcon(icon, win)
    tray.setToolTip("Typyboo")
    tray.show()

    def refresh():
        from app_menu import build_pet_menu
        tray.setContextMenu(build_pet_menu(win))

    tray._refresh = refresh
    refresh()
    tray.activated.connect(
        lambda reason: win.open_settings()
        if reason == QSystemTrayIcon.DoubleClick else None)
    return tray


# ---------------------------------------------------------------- 入口

def main():
    # 上次是提权跑的，这次也提上去——不然游戏里又抓不到按键了。
    # 开机自启带 --autostart，跳过，免得开机弹 UAC 没人点。
    if (os.path.exists(WANT_ADMIN) and not is_admin()
            and AUTOSTART_ARG not in sys.argv):
        if relaunch_as_admin():
            _glog("asked for elevation, exit")
            return 0

    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    if load_app_font():
        app.setFont(QFont("HarmonyOS Sans SC"))
    try:
        if os.path.exists(STOP_FLAG):
            os.remove(STOP_FLAG)
    except Exception:
        pass
    _glog("main up pid=%d admin=%s" % (os.getpid(), is_admin()))

    lock = QLockFile(os.path.join(DATA_DIR, ".mytpingpet.lock"))
    lock.setStaleLockTime(3000)
    if not lock.tryLock(2500):
        _glog("lock busy, exit")
        from PySide6.QtWidgets import QMessageBox
        box = QMessageBox()
        box.setWindowTitle("Typyboo")
        from i18n import tr
        box.setText(tr("已经有一只在跑了，看屏幕右下角。"))
        box.setIcon(QMessageBox.Information)
        box.setStandardButtons(QMessageBox.Ok)
        box.exec()
        return 0
    app._lock = lock
    hold_main_mutex()

    from i18n import set_lang, tr
    cfg = load_config()
    set_lang(cfg.get("lang", "zh"))
    win = PetWindow(cfg)
    if not win.canvas.frames:
        print("assets 里没有图片，至少要 basic.png")
        return 1

    ic = build_app_icon(cfg, win.canvas.frames)
    if not ic.isNull():
        app.setWindowIcon(ic)

    win.show()
    win.apply_flags()
    win.tray = make_tray(win)
    QTimer.singleShot(400, lambda: (win.update_align(), win.update_strip_side()))

    win.guard = spawn_guard()
    app.aboutToQuit.connect(lambda: stop_guard(win.guard))
    # 双向兜底：守护被结束了，主程序把它补回来（时钟那边也是对拉）
    guard_watch = QTimer(win)
    guard_watch.setInterval(4000)
    guard_watch.timeout.connect(ensure_guard)
    guard_watch.start()
    app._guard_watch = guard_watch

    def excepthook(t, v, tb):
        print("".join(traceback.format_exception(t, v, tb)))
    sys.excepthook = excepthook

    if "--shot" in sys.argv:
        i = sys.argv.index("--shot")
        shot = sys.argv[i + 1] if len(sys.argv) > i + 1 else os.path.join(BASE_DIR, "shot.png")
        win.move(60, 60)
        seq = ["W", "Shift", "Enter", "Space", "⌫"]

        def snap():
            from ui_shot import save_shot
            save_shot(win, shot)
            app.quit()

        feeder = QTimer(win)
        feeder.setInterval(700)
        st = {"i": 0, "hold": None}

        def step():
            if st["hold"] is not None:
                win.on_key_up(st["hold"])
                st["hold"] = None
            if st["i"] < len(seq):
                k = seq[st["i"]]
                win.on_key_down(k)
                st["hold"] = k
                st["i"] += 1
            else:
                feeder.stop()
                win.on_key_down("Ctrl")
                QTimer.singleShot(450, snap)

        feeder.timeout.connect(step)
        QTimer.singleShot(300, feeder.start)
        return app.exec()

    win.bridge.start()
    app.aboutToQuit.connect(win.bridge.stop)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
