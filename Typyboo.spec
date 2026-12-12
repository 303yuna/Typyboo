# -*- mode: python ; coding: utf-8 -*-
import os

_common_excludes = [
    'numpy', 'pandas', 'scipy', 'matplotlib',
    'PyQt5', 'PySide6.QtWebEngineCore', 'PySide6.QtWebEngineWidgets',
    'PySide6.Qt3DCore', 'PySide6.Qt3DRender', 'PySide6.QtMultimedia',
    'PySide6.QtQml', 'PySide6.QtQuick', 'PySide6.QtBluetooth',
    'PySide6.QtNfc', 'PySide6.QtPositioning', 'PySide6.QtSensors',
    'PySide6.QtSerialPort', 'PySide6.QtSql', 'PySide6.QtTest',
    'PySide6.QtWebChannel', 'PySide6.QtNetworkAuth',
    'tkinter', 'unittest', 'pydoc', 'doctest',
]

_drop = {
    'opengl32sw.dll', 'qdirect2d.dll', 'qtiff.dll', 'qwebp.dll',
    'qjpeg.dll', 'qtga.dll', 'qmng.dll', 'qico.dll', 'qsvg.dll',
    '_webp.cp313-win_amd64.pyd', '_avif.cp313-win_amd64.pyd',
}


def slim(a):
    a.binaries = [b for b in a.binaries
                  if os.path.basename(b[0]).lower() not in _drop]


# ---- 主程序 ----
a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=[('assets/basic.png', 'assets'), ('assets/left.png', 'assets'),
           ('assets/right.png', 'assets'), ('assets/pattern0.png', 'assets'),
           ('assets/pattern1.png', 'assets'), ('assets/pattern2.png', 'assets'),
           ('fonts/HarmonyOS_Sans_SC_Regular.ttf', 'fonts'),
           ('fonts/HarmonyOS_Sans_SC_Bold.ttf', 'fonts')],
    hiddenimports=['app_menu', 'ui_settings', 'ui_shot', 'i18n'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=_common_excludes,
    noarchive=False,
    optimize=0,
)
slim(a)
pyz = PYZ(a.pure, a.zipped_data)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='Typyboo',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    uac_admin=True,
    icon=['assets/app.ico'],
)

# ---- 独立守护（进程名不同，任务管理器杀不到） ----
g = Analysis(
    ['guard_main.py'],
    pathex=[],
    binaries=[],
    datas=[],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=_common_excludes,
    noarchive=False,
    optimize=0,
)
slim(g)
gpyz = PYZ(g.pure, g.zipped_data)

guard = EXE(
    gpyz,
    g.scripts,
    g.binaries,
    g.datas,
    [],
    name='TypybooGuard',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    uac_admin=True,
    icon=['assets/app.ico'],
)
