# -*- coding: utf-8 -*-
"""右键菜单和托盘菜单共用一份，省得两处各写一遍。"""

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QAction, QActionGroup, QColor, QIcon, QPainter, QPen, QPixmap
from PySide6.QtWidgets import QApplication, QMenu

_CHECK = None
_BLANK = None


def _icons():
    """勾选标记自己画一个，菜单里开了就打勾、没开就留白位。"""
    global _CHECK, _BLANK
    if _CHECK is None:
        pm = QPixmap(12, 12)
        pm.fill(Qt.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.Antialiasing, True)
        pen = QPen(QColor("#0078D7"), 1.8)
        pen.setCapStyle(Qt.RoundCap)
        pen.setJoinStyle(Qt.RoundJoin)
        p.setPen(pen)
        p.drawPolyline([QPointF(2.2, 6.3), QPointF(5.0, 8.9), QPointF(9.8, 3.4)])
        p.end()
        _CHECK = QIcon(pm)

        blank = QPixmap(12, 12)
        blank.fill(Qt.transparent)
        bp = QPainter(blank)
        bp.setPen(QColor(0, 0, 0, 1))
        bp.drawPoint(0, 0)
        bp.end()
        _BLANK = QIcon(blank)
    return _CHECK, _BLANK


def _mark(act, on):
    chk, blank = _icons()
    act.setIcon(chk if on else blank)

MENU_QSS = (
    "QMenu{background:#ffffff;border:1px solid #e3e7ec;border-radius:9px;"
    "padding:4px;font-family:'Microsoft YaHei UI';font-size:11.5px;color:#1b1f24;}"
    "QMenu::item{padding:4px 18px 4px 26px;border-radius:6px;}"
    "QMenu::icon{left:8px;}"
    "QMenu::item:selected{background:#E5F1FB;color:#005A9E;}"
    "QMenu::separator{height:1px;background:#eef1f4;margin:4px 8px;}"
    "QMenu::indicator{width:0;}"
)


def build_pet_menu(win):
    from main import SCALES

    m = QMenu()
    # 父窗口是透明的，菜单会跟着变半透明，这里掐掉
    m.setAttribute(Qt.WA_TranslucentBackground, False)
    m.setAttribute(Qt.WA_NoSystemBackground, False)
    m.setStyleSheet(MENU_QSS)
    # 宠物自己是置顶窗口，普通弹出的菜单会被它压住，这里也置顶
    m.setWindowFlag(Qt.WindowStaysOnTopHint, True)

    act_set = QAction("设置…", m)
    act_set.triggered.connect(win.open_settings)
    _mark(act_set, False)          # 占个位，跟下面带勾的文字才对得齐
    m.addAction(act_set)

    # 游戏里抓不到按键，基本都是权限低了一级
    from main import is_admin, relaunch_as_admin
    if not is_admin():
        act_admin = QAction("以管理员身份重启（游戏里抓按键）", m)
        act_admin.triggered.connect(lambda: _relaunch(win))
        _mark(act_admin, False)
        m.addAction(act_admin)

    m.addSeparator()

    act_keys = QAction("显示按键条", m)
    act_keys.setCheckable(True)
    act_keys.setChecked(bool(win.cfg.get("show_keys", True)))
    _mark(act_keys, act_keys.isChecked())
    act_keys.triggered.connect(lambda on: _toggle(win, act_keys, "show_keys", on))
    m.addAction(act_keys)

    act_top = QAction("始终置顶", m)
    act_top.setCheckable(True)
    act_top.setChecked(bool(win.cfg.get("on_top", True)))
    _mark(act_top, act_top.isChecked())
    act_top.triggered.connect(lambda on: _toggle(win, act_top, "on_top", on))
    m.addAction(act_top)

    act_lock = QAction("锁定位置", m)
    act_lock.setCheckable(True)
    act_lock.setChecked(bool(win.cfg.get("lock_pos")))
    _mark(act_lock, act_lock.isChecked())
    act_lock.triggered.connect(lambda on: _toggle(win, act_lock, "lock_pos", on))
    m.addAction(act_lock)

    m.addSeparator()
    size_menu = m.addMenu("大小")
    size_menu.setStyleSheet(MENU_QSS)
    _mark(size_menu.menuAction(), False)
    group = QActionGroup(size_menu)
    for name, val in SCALES:
        a = QAction(name, size_menu)
        a.setCheckable(True)
        a.setChecked(abs(win.scale - val) < 0.01)
        _mark(a, a.isChecked())
        a.triggered.connect(lambda _=False, v=val, act=a: _scale(win, v, act))
        group.addAction(a)
        size_menu.addAction(a)

    m.addSeparator()
    act_reset = QAction("重置位置", m)
    act_reset.triggered.connect(lambda: win.place_corner("br"))
    _mark(act_reset, False)
    m.addAction(act_reset)

    act_quit = QAction("退出", m)
    act_quit.triggered.connect(QApplication.quit)
    _mark(act_quit, False)
    m.addAction(act_quit)

    from i18n import apply_i18n
    apply_i18n(m)
    return m


def _toggle(win, act, key, on):
    """菜单勾是自己画的图标，Qt 不会跟着 isChecked 变，点完必须自己重画。"""
    on = bool(on)
    act.setChecked(on)          # 大小那组靠 ActionGroup 互斥，这里只管自己
    win.cfg[key] = on
    _mark(act, on)
    win.commit_settings()


def _save(win):
    from main import save_config
    save_config(win.cfg)


def _relaunch(win):
    """先叫新的（会弹 UAC），再把自己退掉让出单实例锁。"""
    from PySide6.QtCore import QTimer
    from main import forget_admin, relaunch_as_admin, remember_admin

    remember_admin()
    if relaunch_as_admin():
        QTimer.singleShot(600, QApplication.quit)
    else:
        forget_admin()


def _scale(win, val, act):
    win.cfg["scale"] = val
    act.setChecked(True)
    # ActionGroup 只帮我们改 isChecked，勾是自己画的，整组都得重画
    grp = act.actionGroup()
    if grp is not None:
        for a in grp.actions():
            _mark(a, a.isChecked())
    else:
        _mark(act, True)
    win.commit_settings()
