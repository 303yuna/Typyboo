# -*- coding: utf-8 -*-
"""
设置面板。照 Typyboo 那张 UI 的排法：顶部标题 + 三颗胶囊 Tab + 白卡片分组，
青绿做强调色，黑色留给选中态和主按钮。
"""

import os
import shutil

import pynput.keyboard as kb
from PySide6.QtCore import QEasingCurve, QRectF, QSize, Qt, QTimer, QVariantAnimation, Signal
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (
    QAbstractButton,
    QApplication,
    QButtonGroup,
    QComboBox,
    QDialog,
    QFileDialog,
    QFrame,
    QSlider,
    QGridLayout,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QPushButton,
    QScrollArea,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from i18n import LANGS, apply_i18n, current_lang, set_lang, tr
from main import (
    ASSET_DIR,
    DEFAULT_CONFIG,
    IMAGE_DIR,
    JELLIES,
    MAX_PATTERNS,
    SCALES,
    SHAKES,
    default_image,
    forget_admin,
    is_admin,
    label_of_key,
    load_config,
    prepare_pixmap,
    relaunch_as_admin,
    remember_admin,
    save_config,
    set_autostart,
)

ACCENT = "#0078D7"
ACCENT_DARK = "#005A9E"
INK = "#12161A"
MUTED = "#8B9198"
TEXT = "#1B2025"

QSS = """
QWidget#root { background: #F6F7F9; }
QFrame#card { background: #FFFFFF; border: 1px solid #E8ECF0; border-radius: 14px; }
QFrame#accent { background: #0078D7; }
QLabel { font-family: 'HarmonyOS Sans SC'; color: #1B2025; }
QLabel#h1 { font-size: 21px; font-weight: 800; color: #0F1316; }
QLabel#h1b { font-size: 12.5px; color: #9AA0A6; }
QLabel#h2 { font-size: 13.5px; font-weight: 700; color: #14181C; }
QLabel#desc { font-size: 11.5px; color: #8B9198; }
QLabel#tag { background: #E1EFFA; color: #005A9E; border-radius: 8px;
             padding: 2px 9px; font-size: 10.5px; }
QLabel#tagOff { background: #F1F3F5; color: #9298A0; border-radius: 8px;
                padding: 2px 9px; font-size: 10.5px; }
QPushButton[role="pill"] { background: #FFFFFF; border: 1px solid #E3E7EC;
    border-radius: 15px; padding: 8px 22px; color: #23282D; font-size: 12.5px;
    font-family: 'HarmonyOS Sans SC'; }
QPushButton[role="pill"]:hover { border-color: #C9D0D6; }
QPushButton[role="pill"]:checked { background: #0078D7; border-color: #0078D7;
    color: #FFFFFF; font-weight: 600; }
QPushButton[role="tab"] { background: #FFFFFF; border: 1px solid #E3E7EC;
    border-radius: 16px; padding: 9px 28px; color: #23282D; font-size: 13px;
    font-family: 'HarmonyOS Sans SC'; }
QPushButton[role="tab"]:checked { background: #12161A; border-color: #12161A;
    color: #FFFFFF; font-weight: 600; }
QPushButton[role="primary"] { background: #0078D7; border: 1px solid #0078D7;
    border-radius: 11px; padding: 8px 16px; color: #FFFFFF; font-size: 12.5px;
    font-weight: 600; font-family: 'HarmonyOS Sans SC'; }
QPushButton[role="primary"]:hover { background: #106EBE; border-color: #106EBE; }
QPushButton[role="ghost"] { background: #FFFFFF; border: 1px solid #E3E7EC;
    border-radius: 11px; padding: 8px 16px; color: #23282D; font-size: 12.5px;
    font-family: 'HarmonyOS Sans SC'; }
QPushButton[role="ghost"]:hover { border-color: #C9D0D6; }
QPushButton[role="dark"] { background: #12161A; border: 1px solid #12161A;
    border-radius: 18px; padding: 10px 32px; color: #FFFFFF; font-size: 13px;
    font-weight: 600; font-family: 'HarmonyOS Sans SC'; }
QPushButton[role="dark"]:hover { background: #262C33; }
QPushButton[role="mini"] { background: #FFFFFF; border: 1px solid #E3E7EC;
    border-radius: 9px; padding: 4px 11px; color: #6C737A; font-size: 11px;
    font-family: 'HarmonyOS Sans SC'; }
QPushButton[role="mini"]:hover { color: #23282D; border-color: #C9D0D6; }
QPushButton[role="trigger"] { background: #F7F8FA; border: 1px solid #E8ECF0;
    border-radius: 10px; padding: 6px 14px; color: #3C4349; font-size: 11.5px;
    font-family: 'HarmonyOS Sans SC'; }
QPushButton[role="trigger"]:hover { border-color: #C9D0D6; background: #FFFFFF; }
/* 卡片里的按钮：英/日文案比中文长，收紧留白，四张才排得下 */
QPushButton[role="cardPrimary"] { background: #0078D7; border: 1px solid #0078D7;
    border-radius: 11px; padding: 7px 9px; color: #FFFFFF; font-size: 11.5px;
    font-weight: 600; font-family: 'HarmonyOS Sans SC'; }
QPushButton[role="cardPrimary"]:hover { background: #106EBE; }
QPushButton[role="cardGhost"] { background: #FFFFFF; border: 1px solid #E3E7EC;
    border-radius: 11px; padding: 7px 9px; color: #23282D; font-size: 11.5px;
    font-family: 'HarmonyOS Sans SC'; }
QPushButton[role="cardGhost"]:hover { border-color: #C9D0D6; }
QPushButton[role="cardMini"] { background: #FFFFFF; border: 1px solid #E3E7EC;
    border-radius: 9px; padding: 3px 8px; color: #6C737A; font-size: 10.5px;
    font-family: 'HarmonyOS Sans SC'; }
QPushButton[role="cardMini"]:hover { color: #23282D; border-color: #C9D0D6; }
QPushButton[role="cardTrigger"] { background: #F7F8FA; border: 1px solid #E8ECF0;
    border-radius: 10px; padding: 5px 9px; color: #3C4349; font-size: 11px;
    font-family: 'HarmonyOS Sans SC'; }
QPushButton[role="cardTrigger"]:hover { border-color: #C9D0D6; background: #FFFFFF; }
QComboBox { background: #FFFFFF; border: 1px solid #E3E7EC; border-radius: 11px;
    padding: 8px 14px; font-size: 12.5px; color: #23282D; min-height: 20px;
    font-family: 'HarmonyOS Sans SC'; }
QComboBox::drop-down { border: none; width: 22px; }
QComboBox QAbstractItemView { border: 1px solid #E3E7EC; background: #FFFFFF;
    selection-background-color: #E5F1FB; selection-color: #005A9E; padding: 4px; }
QSlider { min-height: 22px; }
QSlider::groove:horizontal { height: 4px; background: #E7EBEF; border-radius: 2px; }
QSlider::sub-page:horizontal { background: #0078D7; border-radius: 2px; }
QSlider::handle:horizontal { width: 13px; height: 13px; margin: -6px 0;
    border-radius: 7px; background: #FFFFFF; border: 2px solid #0078D7; }
QSlider::handle:horizontal:hover { background: #E5F1FB; }
QScrollArea { background: transparent; border: none; }
QScrollBar:vertical { width: 8px; background: transparent; margin: 0; }
QScrollBar::handle:vertical { background: #DFE3E8; border-radius: 4px; min-height: 30px; }
QScrollBar::handle:vertical:hover { background: #CFD5DB; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }
/* 按键录制弹窗 */
QDialog#capture { background: #FFFFFF; }
QLabel#capHint { font-size: 11.5px; color: #8B9198; }
QLabel#capKey { font-size: 26px; font-weight: 800; color: #0078D7;
    background: #F2F8FD; border: 2px dashed #B9D9F2; border-radius: 14px;
    padding: 18px 10px; qproperty-alignment: AlignCenter; }
QLabel#capKey[waiting="true"] { color: #9AA0A6; border-color: #E3E7EC;
    background: #F7F8FA; font-size: 15px; font-weight: 500; }
"""


# ---------------------------------------------------------------- 小部件

class Card(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("card")
        self.v = QVBoxLayout(self)
        self.v.setContentsMargins(17, 11, 17, 12)
        self.v.setSpacing(6)

    def title(self, text, right=None):
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(8)
        lb = QLabel(text)
        lb.setObjectName("h2")
        row.addWidget(lb)
        row.addStretch(1)
        if right is not None:
            row.addWidget(right)
        self.v.addLayout(row)
        return lb

    def desc(self, text):
        lb = QLabel(text)
        lb.setObjectName("desc")
        lb.setWordWrap(True)
        self.v.addWidget(lb)
        return lb


class Pills(QWidget):
    """胶囊单选组。"""

    def __init__(self, options, current, callback, parent=None):
        super().__init__(parent)
        self._cb = callback
        self._values = [v for _, v in options]
        self.group = QButtonGroup(self)
        self.group.setExclusive(True)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(10)
        for label, val in options:
            b = QPushButton(label)
            b.setCheckable(True)
            b.setCursor(Qt.PointingHandCursor)
            b.setProperty("role", "pill")
            b.setMinimumWidth(76)
            b.setChecked(val == current)
            self.group.addButton(b)
            b.clicked.connect(lambda _=False, v=val: self._cb(v))
            lay.addWidget(b)
        lay.addStretch(1)

    def set_value(self, value):
        for b, v in zip(self.group.buttons(), self._values):
            b.blockSignals(True)
            b.setChecked(abs(float(v) - float(value)) < 0.005
                         if isinstance(v, (int, float)) else v == value)
            b.blockSignals(False)


class SliderRow(QWidget):
    """标签 + 滑块 + 右边读数。"""

    def __init__(self, label, lo, hi, step, value, on_change, fmt="sec", parent=None):
        super().__init__(parent)
        self.step = step
        self.fmt = fmt
        self._on = on_change

        h = QHBoxLayout(self)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(12)

        lb = QLabel(label)
        lb.setObjectName("h2")
        self.lb = lb
        self._fit_label(label)

        self.s = QSlider(Qt.Horizontal)
        self.s.setRange(int(round(lo / step)), int(round(hi / step)))
        self.s.setSingleStep(1)
        self.s.setPageStep(2)
        self.s.setCursor(Qt.PointingHandCursor)
        self.s.valueChanged.connect(self._changed)

        self.val = QLabel()
        self.val.setObjectName("desc")
        self.val.setFixedWidth(48)
        self.val.setAlignment(Qt.AlignRight | Qt.AlignVCenter)

        h.addWidget(lb)
        h.addWidget(self.s, 1)
        h.addWidget(self.val)

        self.set_value(value)

    def _fit_label(self, text):
        fm = QFontMetrics(self.lb.font())
        self.lb.setFixedWidth(min(170, max(96, fm.horizontalAdvance(text) + 10)))

    def retranslate(self, text):
        self._fit_label(text)

    def _text(self):
        v = self.s.value() * self.step
        if self.fmt == "pct":
            return "%d%%" % round(v * 100)
        if self.fmt == "px":
            return "%d px" % round(v)
        return "%.1f %s" % (v, tr("秒"))

    def _changed(self, _v):
        self.val.setText(self._text())
        if self._on:
            self._on(round(self.s.value() * self.step, 2))

    def set_value(self, v):
        idx = int(round(float(v) / self.step))
        idx = max(self.s.minimum(), min(self.s.maximum(), idx))
        self.s.blockSignals(True)
        self.s.setValue(idx)
        self.s.blockSignals(False)
        self.val.setText(self._text())


class Switch(QAbstractButton):
    """开关。Qt 的 QCheckBox 画不出圆钮，自己抹一遍。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setCheckable(True)
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedSize(46, 26)
        self._t = 0.0
        self._anim = QVariantAnimation(self)
        self._anim.setDuration(150)
        self._anim.setEasingCurve(QEasingCurve.OutCubic)
        self._anim.valueChanged.connect(self._on_anim)
        self.toggled.connect(self._start)

    def sizeHint(self):
        return QSize(46, 26)

    def _start(self, on):
        self._anim.stop()
        self._anim.setStartValue(float(self._t))
        self._anim.setEndValue(1.0 if on else 0.0)
        self._anim.start()

    def _on_anim(self, v):
        self._t = float(v)
        self.update()

    def set_value(self, on):
        self.blockSignals(True)
        self.setChecked(bool(on))
        self.blockSignals(False)
        self._anim.stop()
        self._t = 1.0 if on else 0.0
        self.update()

    def paintEvent(self, ev):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        h = 26.0
        r = h / 2
        track_off = QColor("#DFE4E9")
        track_on = QColor(ACCENT)
        c = QColor(
            int(track_off.red() + (track_on.red() - track_off.red()) * self._t),
            int(track_off.green() + (track_on.green() - track_off.green()) * self._t),
            int(track_off.blue() + (track_on.blue() - track_off.blue()) * self._t),
        )
        p.setPen(Qt.NoPen)
        p.setBrush(c)
        p.drawRoundedRect(QRectF(0, 0, 46, h), r, r)

        knob_x = 3 + self._t * (46 - 20 - 6)
        p.setBrush(QColor(255, 255, 255))
        p.setPen(QPen(QColor(0, 0, 0, 12), 1))
        p.drawEllipse(QRectF(knob_x, 3, 20, 20))
        p.end()


class CheckerPreview(QWidget):
    """透明底的格子背景 + 居中的图，像 PS 的图层预览。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.pm = None
        self.setFixedSize(176, 118)

    def set_pixmap(self, pm):
        self.pm = pm
        self.update()

    def paintEvent(self, ev):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setRenderHint(QPainter.SmoothPixmapTransform, True)

        clip = QRectF(0, 0, self.width(), self.height())
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#FFFFFF"))
        p.drawRoundedRect(clip, 12, 12)

        p.save()
        path = QRectF(1, 1, self.width() - 2, self.height() - 2)
        p.setClipPath(_rounded(path, 11))
        step = 11
        p.setPen(Qt.NoPen)
        for y in range(0, self.height(), step):
            for x in range(0, self.width(), step):
                if (x // step + y // step) % 2 == 0:
                    p.setBrush(QColor("#F2F4F6"))
                    p.drawRect(x, y, step, step)
        p.restore()

        if self.pm is not None and not self.pm.isNull():
            avail_w = self.width() - 20
            avail_h = self.height() - 20
            s = min(avail_w / self.pm.width(), avail_h / self.pm.height())
            w = self.pm.width() * s
            h = self.pm.height() * s
            x = (self.width() - w) / 2
            y = (self.height() - h) / 2
            p.drawPixmap(QRectF(x, y, w, h), self.pm, QRectF(self.pm.rect()))

        p.setPen(QPen(QColor("#E8ECF0"), 1))
        p.setBrush(Qt.NoBrush)
        p.drawRoundedRect(QRectF(0.5, 0.5, self.width() - 1, self.height() - 1), 12, 12)
        p.end()


def _rounded(rect, r):
    from PySide6.QtGui import QPainterPath
    path = QPainterPath()
    path.addRoundedRect(rect, r, r)
    return path


class ImageCard(Card):
    """一张图一格：标题 + 标签 + 预览 + 两个按钮。宽度写死，三种语言排版一致。"""

    def __init__(self, title, sub, on_pick, on_reset, pm_size=(126, 84), parent=None):
        super().__init__(parent)
        self.setFixedWidth(176)
        self.row = QHBoxLayout()
        self.row.setContentsMargins(0, 0, 0, 0)
        lb = QLabel(title)
        lb.setObjectName("h2")
        self.row.addWidget(lb)
        self.row.addStretch(1)
        self.tag = QLabel("默认")
        self.tag.setObjectName("tagOff")
        self.row.addWidget(self.tag)
        self.v.addLayout(self.row)

        if sub:
            sub_lb = QLabel(sub)
            sub_lb.setObjectName("desc")
            self.v.addWidget(sub_lb)

        self.preview = CheckerPreview()
        self.preview.setFixedSize(pm_size[0], pm_size[1])
        self.v.addWidget(self.preview, 0, Qt.AlignHCenter)

        btns = QHBoxLayout()
        btns.setContentsMargins(0, 4, 0, 0)
        btns.setSpacing(6)
        b_pick = QPushButton("更换")
        b_pick.setProperty("role", "cardPrimary")
        b_pick.setCursor(Qt.PointingHandCursor)
        b_pick.clicked.connect(on_pick)
        b_reset = QPushButton("默认")
        b_reset.setProperty("role", "cardGhost")
        b_reset.setCursor(Qt.PointingHandCursor)
        b_reset.clicked.connect(on_reset)
        btns.addWidget(b_pick, 1)
        btns.addWidget(b_reset, 1)
        self.v.addLayout(btns)

    def set_custom(self, custom):
        self.tag.setText(tr("自定义") if custom else tr("默认"))
        self.tag.setObjectName("tag" if custom else "tagOff")
        self.tag.style().unpolish(self.tag)
        self.tag.style().polish(self.tag)


class PatternCard(Card):
    def __init__(self, title, on_pick, on_reset, on_trigger, on_remove, parent=None):
        super().__init__(parent)
        self.setFixedWidth(176)
        self.row = QHBoxLayout()
        self.row.setContentsMargins(0, 0, 0, 0)
        lb = QLabel(title)
        lb.setObjectName("h2")
        self.row.addWidget(lb)
        self.row.addStretch(1)
        b_del = QPushButton("删除")
        b_del.setProperty("role", "cardMini")
        b_del.setCursor(Qt.PointingHandCursor)
        b_del.clicked.connect(on_remove)
        self.row.addWidget(b_del)
        self.v.addLayout(self.row)

        self.trigger = QPushButton("触发：")
        self.trigger.setProperty("role", "cardTrigger")
        self.trigger.setCursor(Qt.PointingHandCursor)
        self.trigger.clicked.connect(on_trigger)
        self.trigger.setMaximumWidth(150)
        self.v.addWidget(self.trigger, 0, Qt.AlignLeft)

        self.preview = CheckerPreview()
        self.preview.setFixedSize(126, 74)
        self.v.addWidget(self.preview, 0, Qt.AlignHCenter)

        btns = QHBoxLayout()
        btns.setContentsMargins(0, 2, 0, 0)
        btns.setSpacing(6)
        b_pick = QPushButton("更换")
        b_pick.setProperty("role", "cardPrimary")
        b_pick.setCursor(Qt.PointingHandCursor)
        b_pick.clicked.connect(on_pick)
        b_reset = QPushButton("默认")
        b_reset.setProperty("role", "cardGhost")
        b_reset.setCursor(Qt.PointingHandCursor)
        b_reset.clicked.connect(on_reset)
        btns.addWidget(b_pick, 1)
        btns.addWidget(b_reset, 1)
        self.v.addLayout(btns)

    def set_trigger(self, text):
        self.trigger.setText(tr("触发：") + text)


class PresetCard(Card):
    def __init__(self, name, desc, params, thumb, on_click, parent=None):
        super().__init__(parent)
        self.name = name
        self._on = on_click
        self._active = False
        self.setCursor(Qt.PointingHandCursor)
        self.setMinimumHeight(232)
        lb = QLabel(name)
        lb.setObjectName("h2")
        self.v.addWidget(lb)

        slot = QWidget()
        slot.setFixedHeight(108)
        sl = QVBoxLayout(slot)
        sl.setContentsMargins(0, 4, 0, 4)
        if thumb is not None and not thumb.isNull():
            pic = QLabel()
            pic.setPixmap(thumb)
            pic.setAlignment(Qt.AlignCenter)
            sl.addWidget(pic, 0, Qt.AlignHCenter)
        self.v.addWidget(slot)

        d = QLabel(desc)
        d.setObjectName("desc")
        d.setWordWrap(True)
        self.v.addWidget(d)
        self.v.addStretch(1)
        pr = QLabel(params)
        pr.setObjectName("tag")
        pr.setAlignment(Qt.AlignCenter)
        self.v.addWidget(pr, 0, Qt.AlignLeft)

    def set_active(self, on):
        self._active = on
        self.setStyleSheet(
            "QFrame#card{background:#FFFFFF;border:2px solid %s;border-radius:14px;}"
            % ACCENT if on else
            "QFrame#card{background:#FFFFFF;border:1px solid #E8ECF0;border-radius:14px;}")
        self.update()

    def mousePressEvent(self, ev):
        if ev.button() == Qt.LeftButton:
            self._on(self.name)
        super().mousePressEvent(ev)


# ---------------------------------------------------------------- 面板

KEY_PRETTY = {
    "?": "Shift + /",
    "Enter": "Return",
    "⌫": "Back",
    "Space": "Space",
    "Tab": "Tab",
    "Shift": "Shift",
    "Ctrl": "Ctrl",
    "Alt": "Alt",
    "Win": "Win",
    "←": "←",
    "→": "→",
    "↑": "↑",
    "↓": "↓",
}


def pretty_key(k):
    if not k:
        return tr("未绑定")
    return KEY_PRETTY.get(k, k)


class KeyCaptureDialog(QDialog):
    """按键录制：按下什么键就录什么，Esc / 方向键这类特殊键也能直接按。"""

    captured = Signal(str)

    def __init__(self, current="", parent=None):
        super().__init__(parent)
        self.setObjectName("capture")
        self.setWindowTitle(tr("绑定触发键"))
        self.setWindowFlag(Qt.WindowStaysOnTopHint, True)
        self.setStyleSheet(QSS)
        self.setFixedSize(360, 250)
        self.value = current or ""
        self.captured.connect(self._on_captured)
        self.listener = None

        v = QVBoxLayout(self)
        v.setContentsMargins(22, 18, 22, 16)
        v.setSpacing(12)

        title = QLabel(tr("绑定触发键"))
        title.setObjectName("h1")
        v.addWidget(title)

        hint = QLabel(tr("按下你想绑定的键，Esc 这种也能直接按。"))
        hint.setObjectName("capHint")
        hint.setWordWrap(True)
        v.addWidget(hint)

        self.cap = QLabel(tr("等待按键…"))
        self.cap.setObjectName("capKey")
        self.cap.setProperty("waiting", True)
        self.cap.setMinimumHeight(76)
        if self.value:
            self.cap.setText(pretty_key(self.value))
            self.cap.setProperty("waiting", False)
        v.addWidget(self.cap, 1)

        row = QHBoxLayout()
        row.setSpacing(8)
        b_clear = QPushButton(tr("清除绑定"))
        b_clear.setProperty("role", "ghost")
        b_cancel = QPushButton(tr("取消"))
        b_cancel.setProperty("role", "ghost")
        b_ok = QPushButton(tr("确定"))
        b_ok.setProperty("role", "primary")
        for b in (b_clear, b_cancel, b_ok):
            b.setCursor(Qt.PointingHandCursor)
        b_clear.clicked.connect(self._clear)
        b_cancel.clicked.connect(self.reject)
        b_ok.clicked.connect(self.accept)
        row.addWidget(b_clear)
        row.addStretch(1)
        row.addWidget(b_cancel)
        row.addWidget(b_ok)
        v.addLayout(row)

    def _on_captured(self, label):
        self.value = label
        self.cap.setText(pretty_key(label) if label else tr("未绑定"))
        self.cap.setProperty("waiting", False)
        self.cap.style().unpolish(self.cap)
        self.cap.style().polish(self.cap)

    def _clear(self):
        self.value = ""
        self.cap.setText(tr("等待按键…"))
        self.cap.setProperty("waiting", True)
        self.cap.style().unpolish(self.cap)
        self.cap.style().polish(self.cap)

    def _on_press(self, key):
        label = label_of_key(key)
        if label:
            self.captured.emit(label)

    def keyPressEvent(self, ev):
        # Esc / Enter 交给录制逻辑，不当成关闭或确定
        if ev.key() in (Qt.Key_Escape, Qt.Key_Return, Qt.Key_Enter):
            return
        super().keyPressEvent(ev)

    def exec(self):
        # 录制时停掉主程序的钩子，免得按键让宠物又跳又冒键帽
        main_bridge = getattr(getattr(self.parent(), "win", None), "bridge", None)
        main_was_on = bool(main_bridge and main_bridge.listener)
        if main_was_on:
            main_bridge.stop()
        self.listener = kb.Listener(on_press=self._on_press)
        self.listener.daemon = True
        self.listener.start()
        try:
            return super().exec()
        finally:
            if self.listener:
                self.listener.stop()
                self.listener = None
            if main_was_on:
                main_bridge.start()

    @classmethod
    def capture(cls, current, parent=None):
        d = cls(current, parent)
        if d.exec() == QDialog.Accepted:
            return d.value, True
        return current, False


class SettingsWindow(QWidget):
    def __init__(self, win):
        super().__init__(None)
        self.win = win
        self.cfg = win.cfg
        self.setWindowTitle("Typyboo - 设置")
        # 宠物永远置顶，面板也得上去，不然被它挡一角
        self.setWindowFlag(Qt.WindowStaysOnTopHint, True)
        self.setObjectName("root")
        self.setStyleSheet(QSS)
        self.setFixedSize(806, 852)
        self.setMinimumWidth(780)

        self._save_timer = QTimer(self)
        self._save_timer.setSingleShot(True)
        self._save_timer.setInterval(160)
        self._save_timer.timeout.connect(self._commit)

        self._build()
        self.sync_all()
        self.setWindowTitle(tr("Typyboo - 设置"))
        apply_i18n(self)

        scr = QApplication.primaryScreen().availableGeometry()
        self.move(scr.center() - self.rect().center())

    # ---------- 骨架
    def _build(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        body = QWidget()
        root.addWidget(body, 1)
        v = QVBoxLayout(body)
        v.setContentsMargins(24, 18, 24, 14)
        v.setSpacing(12)

        # Tab
        tabs = QHBoxLayout()
        tabs.setSpacing(12)
        self.tab_group = QButtonGroup(self)
        self.tab_group.setExclusive(True)
        self.tabs = []
        for i, name in enumerate(("基本设置", "图像设置", "预设设置")):
            b = QPushButton(name)
            b.setCheckable(True)
            b.setCursor(Qt.PointingHandCursor)
            b.setProperty("role", "tab")
            b.setChecked(i == 0)
            b.clicked.connect(lambda _=False, idx=i: self._switch(idx))
            self.tab_group.addButton(b)
            self.tabs.append(b)
            tabs.addWidget(b)
        tabs.addStretch(1)
        v.addLayout(tabs)

        self.stack = QStackedWidget()
        v.addWidget(self.stack, 1)
        self.stack.addWidget(self._page_basic())
        self.stack.addWidget(self._page_images())
        self.stack.addWidget(self._page_presets())

        # 底栏
        foot = QHBoxLayout()
        left = QHBoxLayout()
        left.setSpacing(14)
        left.setAlignment(Qt.AlignVCenter)
        tip = QLabel("更改的设置会立即生效并自动保存。")
        tip.setObjectName("desc")
        left.addWidget(tip)
        self.lb_admin = QLabel()
        self.lb_admin.setObjectName("desc")
        left.addWidget(self.lb_admin)
        self.b_admin = QPushButton("以管理员身份重启")
        self.b_admin.setProperty("role", "mini")
        self.b_admin.setCursor(Qt.PointingHandCursor)
        self.b_admin.clicked.connect(self._relaunch_admin)
        left.addWidget(self.b_admin)
        foot.addLayout(left)
        foot.addStretch(1)
        b_close = QPushButton("关闭")
        b_close.setProperty("role", "dark")
        b_close.setCursor(Qt.PointingHandCursor)
        b_close.clicked.connect(self.close)
        foot.addWidget(b_close)
        v.addLayout(foot)

        self.setWindowTitle(tr("Typyboo - 设置"))
        apply_i18n(self)
        # 英文比中文宽，翻译后按实际文字重算滑块标签，免得被截断
        for sl in getattr(self, "_sliders", []):
            sl.retranslate(sl.lb.text())

    def _switch(self, idx):
        self.stack.setCurrentIndex(idx)
        for i, b in enumerate(self.tabs):
            b.setChecked(i == idx)

    def _scroll(self, content):
        sc = QScrollArea()
        sc.setWidgetResizable(True)
        sc.setFrameShape(QFrame.NoFrame)
        sc.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        holder = QWidget()
        lay = QVBoxLayout(holder)
        lay.setContentsMargins(0, 2, 6, 2)
        lay.setSpacing(12)
        lay.addWidget(content)
        lay.addStretch(1)
        sc.setWidget(holder)
        return sc

    # ---------- 基本设置
    def _page_basic(self):
        page = QWidget()
        v = QVBoxLayout(page)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(8)

        # 宠物：大小 + 抖动 合成一张，别再摆两张空卡片
        c1 = Card()
        grid = QGridLayout()

        # 语言：三语切换，选中即重建面板
        # 四个标签统一按当前语言实测宽度，别写死 42——英文 "Language" 会被裁掉一半。
        # 切语言会重建面板，所以每次都会按新语言重新量。
        lb_lang = QLabel(tr("语言"))
        lb_size = QLabel(tr("大小"))
        lb_shake = QLabel(tr("跳动").strip().capitalize())
        lb_jelly = QLabel(tr("Q 弹"))
        labels = (lb_lang, lb_size, lb_shake, lb_jelly)
        fm_lb = QFontMetrics(lb_lang.font())
        lw = max(fm_lb.horizontalAdvance(lb.text()) for lb in labels) + 10
        for lb in labels:
            lb.setFixedWidth(lw)
            lb.setStyleSheet("color:#5C636A;")

        self.pills_lang = Pills(LANGS, current_lang(), self._set_lang)
        grid.setContentsMargins(0, 2, 0, 2)
        grid.setHorizontalSpacing(16)
        grid.setVerticalSpacing(12)

        self.pills_size = Pills(SCALES, float(self.cfg.get("scale", 1.0)),
                                self._set_scale)
        self.pills_shake = Pills(SHAKES, int(self.cfg.get("shake", 2)),
                                 lambda val: self._set("shake", int(val)))
        grid.addWidget(lb_size, 0, 0)
        grid.addWidget(self.pills_size, 0, 1)
        grid.addWidget(lb_shake, 1, 0)
        grid.addWidget(self.pills_shake, 1, 1)

        self.pills_jelly = Pills(JELLIES, int(self.cfg.get("jelly", 2)),
                                 lambda val: self._set("jelly", int(val)))
        grid.addWidget(lb_jelly, 2, 0)
        grid.addWidget(self.pills_jelly, 2, 1)
        grid.addWidget(lb_lang, 3, 0)
        grid.addWidget(self.pills_lang, 3, 1)
        grid.setColumnStretch(1, 1)
        c1.v.addLayout(grid)
        v.addWidget(c1)

        # 窗口 / 任务栏 / 启动：合成一张无标题卡，标题本来就是废话
        c4 = Card()
        b_reset_pos = QPushButton("重置位置")
        b_reset_pos.setProperty("role", "mini")
        b_reset_pos.setCursor(Qt.PointingHandCursor)
        b_reset_pos.clicked.connect(lambda: self.win.place_corner("br"))

        self.sw_top = Switch()
        self.sw_top.toggled.connect(lambda on: self._set("on_top", bool(on)))
        self._switch_row(c4, "始终置顶", "一直显示在其他窗口上面。",
                         self.sw_top, right=b_reset_pos)

        self.sw_lock = Switch()
        self.sw_lock.toggled.connect(lambda on: self._set("lock_pos", bool(on)))
        self._switch_row(c4, "锁定位置", "打开后位置锁定且鼠标的操作不会受到遮挡。", self.sw_lock)

        self.sw_auto = Switch()
        self.sw_auto.toggled.connect(lambda on: self._set("autostart", bool(on)))
        self._switch_row(c4, "开机自动运行", None, self.sw_auto)
        v.addWidget(c4)

        # 按键条
        c6 = Card()
        self.sw_keys = Switch()
        self.sw_keys.toggled.connect(lambda on: self._set("show_keys", bool(on)))
        self._switch_row(c6, "显示按过的键", "按下发亮，松开慢慢淡掉。",
                         self.sw_keys)

        self.sl_fade = SliderRow("淡出速度", 0.1, 2.0, 0.1,
                                 float(self.cfg.get("key_fade", 0.8)),
                                 lambda v: self._set("key_fade", float(v)))
        c6.v.addWidget(self.sl_fade)

        self.sl_hold = SliderRow("淡出间隔", 0.1, 2.0, 0.1,
                                 float(self.cfg.get("key_hold", 1.0)),
                                 lambda v: self._set("key_hold", float(v)))
        c6.v.addWidget(self.sl_hold)

        self.sl_alpha = SliderRow("不透明度", 0.2, 1.0, 0.05,
                                  float(self.cfg.get("key_alpha", 0.9)),
                                  lambda v: self._set("key_alpha", float(v)),
                                  fmt="pct")
        c6.v.addWidget(self.sl_alpha)

        self.sl_gap = SliderRow("离头顶距离", 0, 60, 1,
                                int(self.cfg.get("key_gap", 10)),
                                lambda v: self._set("key_gap", int(v)),
                                fmt="px")
        c6.v.addWidget(self.sl_gap)

        self.sl_strip = SliderRow("键条粗细", 30, 80, 1,
                                  int(self.cfg.get("strip_h", 40)),
                                  lambda v: self._set("strip_h", int(v)),
                                  fmt="px")
        c6.v.addWidget(self.sl_strip)
        self._sliders = [self.sl_fade, self.sl_hold, self.sl_alpha,
                         self.sl_gap, self.sl_strip]

        lb_num = QLabel("显示数量")
        lb_num.setObjectName("h2")
        row_n = QHBoxLayout()
        row_n.setSpacing(12)
        row_n.addWidget(lb_num)
        self.pills_num = Pills([("1", 1), ("2", 2), ("3", 3), ("5", 5),
                                ("8", 8), ("10", 10)],
                               int(self.cfg.get("max_keys", 5)),
                               lambda val: self._set("max_keys", int(val)))
        row_n.addWidget(self.pills_num, 1)
        c6.v.addLayout(row_n)
        v.addWidget(c6)

        v.addStretch(1)
        return self._scroll(page)

    # ---------- 图像设置
    def _page_images(self):
        page = QWidget()
        v = QVBoxLayout(page)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(8)

        grid = QGridLayout()
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(12)

        self.img_cards = {}
        specs = [("basic", "基本", "静止时"),
                 ("left", "左手", "打字中（左手）"),
                 ("right", "右手", "打字中（右手）"),
                 ("icon", "图标", None)]
        for col, (which, title, sub) in enumerate(specs):
            card = ImageCard(
                title, sub,
                lambda _=False, w=which: self._pick_image(w),
                lambda _=False, w=which: self._reset_image(w),
                pm_size=(126, 84))
            grid.addWidget(card, 0, col)
            self.img_cards[which] = card

        for col in range(4):
            grid.setColumnStretch(col, 1)
        v.addLayout(grid)

        # 图案列表：可增删，最多 MAX_PATTERNS 个
        head = QHBoxLayout()
        head.setContentsMargins(2, 4, 2, 0)
        self.lb_pat_count = QLabel("图案列表")
        self.lb_pat_count.setObjectName("h2")
        head.addWidget(self.lb_pat_count)
        head.addStretch(1)
        self.b_add_pat = QPushButton("＋ 添加图案")
        self.b_add_pat.setProperty("role", "mini")
        self.b_add_pat.setCursor(Qt.PointingHandCursor)
        self.b_add_pat.clicked.connect(self._add_pattern)
        head.addWidget(self.b_add_pat)
        v.addLayout(head)

        self.pat_grid = QGridLayout()
        self.pat_grid.setHorizontalSpacing(12)
        self.pat_grid.setVerticalSpacing(12)
        for col in range(4):
            self.pat_grid.setColumnStretch(col, 1)
        v.addLayout(self.pat_grid)

        tips = [
            "每个图案绑一个键，按下的那一刻换成那张图。",
            "换图会复制到程序目录，按透明边裁齐再缩放。",
            "三张主图最好同尺寸、同姿势，切换才不跳。",
        ]
        notes = QWidget()
        nv = QVBoxLayout(notes)
        nv.setContentsMargins(2, 6, 6, 6)
        nv.setSpacing(6)
        for line in tips:
            lb = QLabel(line)
            lb.setObjectName("desc")
            lb.setWordWrap(True)
            nv.addWidget(lb)
        v.addWidget(notes)

        self.pat_cards = []
        self._rebuild_patterns()
        v.addStretch(1)
        return self._scroll(page)

    def _rebuild_patterns(self):
        """按当前配置重建图案卡片。索引跟 patterns 列表一一对应。"""
        while self.pat_grid.count():
            item = self.pat_grid.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()
        self.pat_cards = []
        pats = self.cfg.get("patterns") or []
        for i in range(len(pats)):
            card = PatternCard(
                tr("图案 %d") % (i + 1),
                lambda _=False, j=i: self._pick_pattern(j),
                lambda _=False, j=i: self._reset_pattern(j),
                lambda _=False, j=i: self._edit_trigger(j),
                lambda _=False, j=i: self._remove_pattern(j))
            self.pat_grid.addWidget(card, i // 4, i % 4)
            self.pat_cards.append(card)
        self.lb_pat_count.setText(tr("图案列表 (%d/%d)") % (len(pats), MAX_PATTERNS))
        self.b_add_pat.setEnabled(len(pats) < MAX_PATTERNS)
        self._sync_patterns()

    def _sync_patterns(self):
        c = self.cfg
        for i, card in enumerate(self.pat_cards):
            item = c["patterns"][i]
            card.set_trigger(pretty_key(item.get("key")))
            card.preview.set_pixmap(self._current_pattern(i))

    # ---------- 预设
    def _page_presets(self):
        page = QWidget()
        v = QVBoxLayout(page)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(8)

        intro = QLabel("挑一个现成的组合，点一下就用上。之后还能在基本设置里细调。")
        intro.setObjectName("desc")
        v.addWidget(intro)

        grid = QGridLayout()
        grid.setSpacing(13)
        presets = [
            ("安静", "小号、不跳，按键只停 1 秒。开视频、写文档时用。",
             "小 ・ 不跳 ・ 1 秒 ・ 8 个"),
            ("标准", "中号、2 级跳动、按键停 2 秒。日常就用这个。",
             "中 ・ 2 级 ・ 2 秒 ・ 16 个"),
            ("活泼", "大号、3 级跳动、按键停 3.5 秒，露出一大排键帽。",
             "大 ・ 3 级 ・ 3.5 秒 ・ 22 个"),
        ]
        base = self.win.canvas.frames.get("basic")

        def thumb(h):
            if base is None or base.isNull():
                return None
            return base.scaledToHeight(h, Qt.SmoothTransformation)

        heights = {"安静": 62, "标准": 80, "活泼": 96}
        self.preset_cards = {}
        for col, (name, desc, params) in enumerate(presets):
            card = PresetCard(name, desc, params, thumb(heights.get(name, 80)),
                              self._apply_preset)
            grid.addWidget(card, 0, col)
            self.preset_cards[name] = card
        for col in range(3):
            grid.setColumnStretch(col, 1)
        v.addLayout(grid)

        cur = Card()
        cur.title("当前组合")
        self.lb_current = QLabel()
        self.lb_current.setObjectName("desc")
        self.lb_current.setWordWrap(True)
        cur.v.addWidget(self.lb_current)
        b_now = QPushButton("把这些存成我的默认")
        b_now.setProperty("role", "ghost")
        b_now.setCursor(Qt.PointingHandCursor)
        b_now.clicked.connect(self._save_current)
        cur.v.addWidget(b_now, 0, Qt.AlignLeft)
        v.addWidget(cur)

        v.addStretch(1)
        return self._scroll(page)

    # ---------- 小工具
    def _switch_row(self, card, label, note, sw, right=None):
        row = QHBoxLayout()
        row.setContentsMargins(0, 2, 0, 0)
        row.setSpacing(10)
        lb = QLabel(label)
        lb.setObjectName("h2")
        row.addWidget(lb)
        row.addStretch(1)
        if right is not None:
            row.addWidget(right)
        row.addWidget(sw, 0, Qt.AlignRight | Qt.AlignVCenter)
        card.v.addLayout(row)
        if note:
            d = QLabel(note)
            d.setObjectName("desc")
            d.setWordWrap(True)
            card.v.addWidget(d)

    # ---------- 同步
    def sync_all(self):
        c = self.cfg
        self.pills_size.set_value(float(c.get("scale", 1.0)))
        self.pills_shake.set_value(int(c.get("shake", 2)))
        self.pills_jelly.set_value(int(c.get("jelly", 2)))
        self.sw_top.set_value(bool(c.get("on_top", True)))
        self.sw_lock.set_value(bool(c.get("lock_pos", False)))
        self.sw_auto.set_value(bool(c.get("autostart", False)))
        self.sw_keys.set_value(bool(c.get("show_keys", True)))
        self.sl_fade.set_value(float(c.get("key_fade", 0.8)))
        self.sl_hold.set_value(float(c.get("key_hold", 1.0)))
        self.sl_alpha.set_value(float(c.get("key_alpha", 0.9)))
        self.sl_gap.set_value(int(c.get("key_gap", 10)))
        self.sl_strip.set_value(int(c.get("strip_h", 40)))
        self.pills_num.set_value(int(c.get("max_keys", 5)))
        self._update_admin()

        for which, card in self.img_cards.items():
            card.set_custom(bool((c.get("images") or {}).get(which)))
            card.preview.set_pixmap(self._current_pixmap(which))

        if len(self.pat_cards) != len(c.get("patterns") or []):
            self._rebuild_patterns()
        else:
            self._sync_patterns()

        name = c.get("preset") or "标准"
        for n, card in self.preset_cards.items():
            card.set_active(n == name)
        self.lb_current.setText(self._summary())

    def _update_admin(self):
        # 这段文案每次 sync_all 都会重设，必须现翻，不然切语言后又变回中文
        if is_admin():
            self.lb_admin.setText(tr("以管理员权限启动，游戏里的按键也能抓到。"))
            self.b_admin.setVisible(False)
        else:
            self.lb_admin.setText(tr("普通权限，游戏以管理员运行时抓不到按键。"))
            self.b_admin.setVisible(True)

    def _relaunch_admin(self):
        remember_admin()          # 记住，以后启动自动提权（开机自启除外）
        if relaunch_as_admin():
            QTimer.singleShot(500, QApplication.quit)
        else:
            forget_admin()

    def _current_pixmap(self, which):
        custom = (self.cfg.get("images") or {}).get(which)
        if which == "icon":
            icon_local = os.path.join(IMAGE_DIR, "icon.png")
            fallback = icon_local if os.path.exists(icon_local) else os.path.join(ASSET_DIR, "app.ico")
            return prepare_pixmap(custom or fallback, "img_icon")
        path = custom or default_image(which)
        return prepare_pixmap(path, ("img_%s" % which) if custom else ("def_%s" % which))

    def _current_pattern(self, i):
        path = self.cfg["patterns"][i].get("path")
        if path:
            return prepare_pixmap(path, "pat_%d" % i)
        if i < 3:
            return prepare_pixmap(default_image("pattern%d" % i), "defpat_%d" % i)
        return None

    # ---------- 改动
    def _set(self, key, value):
        self.cfg[key] = value
        self._save_timer.start()

    def _set_lang(self, code):
        if code == current_lang():
            return
        self.cfg["lang"] = code
        set_lang(code)
        save_config(self.cfg)
        # 重建面板，让所有文案按新语言重画
        self.win.settings = None
        self.win.open_settings()
        self.close()

    def _set_scale(self, val):
        self.cfg["scale"] = float(val)
        self.cfg["preset"] = ""
        for n, card in self.preset_cards.items():
            card.set_active(False)
        self._save_timer.start()

    def _commit(self):
        if self._save_timer.isActive():
            self._save_timer.stop()
        set_autostart(bool(self.cfg.get("autostart")))
        self.win.commit_settings()

    def closeEvent(self, ev):
        # 防抖还没到点就关窗，先把改动落盘，免得白改
        if self._save_timer.isActive():
            self._commit()
        super().closeEvent(ev)

    # ---------- 图片操作
    def _pick_image(self, which):
        path, _ = QFileDialog.getOpenFileName(
            self, "挑一张图", "", "图片 (*.png *.jpg *.jpeg *.gif *.webp)")
        if not path:
            return
        try:
            os.makedirs(IMAGE_DIR, exist_ok=True)
            ext = os.path.splitext(path)[1].lower() or ".png"
            dst = os.path.join(IMAGE_DIR, "%s%s" % (which, ext))
            shutil.copyfile(path, dst)
        except Exception as e:
            print("复制图片失败:", e)
            return
        self.cfg["images"][which] = dst
        if which == "icon":
            self.win.apply_icon()
        else:
            self.win.reload_images()
            self.win.apply_settings()
        if self.img_cards[which].tag.objectName() != "tag":
            self.img_cards[which].set_custom(True)
        self.img_cards[which].preview.set_pixmap(self._current_pixmap(which))
        save_config(self.cfg)

    def _reset_image(self, which):
        self.cfg["images"][which] = None
        if which == "icon":
            self.win.apply_icon()
        else:
            self.win.reload_images()
            self.win.apply_settings()
        self.img_cards[which].set_custom(False)
        self.img_cards[which].preview.set_pixmap(self._current_pixmap(which))
        save_config(self.cfg)

    def _pick_pattern(self, i):
        path, _ = QFileDialog.getOpenFileName(
            self, "挑一张图", "", "图片 (*.png *.jpg *.jpeg *.gif *.webp)")
        if not path:
            return
        try:
            os.makedirs(IMAGE_DIR, exist_ok=True)
            ext = os.path.splitext(path)[1].lower() or ".png"
            # 用时间戳命名，删掉再添加时不会覆盖到别的图案
            import time as _time
            dst = os.path.join(IMAGE_DIR, "pattern_%d%s" % (
                int(_time.time() * 1000), ext))
            shutil.copyfile(path, dst)
        except Exception as e:
            print("复制图片失败:", e)
            return
        self.cfg["patterns"][i]["path"] = dst
        self.win.reload_images()
        self.win.apply_settings()
        self.pat_cards[i].preview.set_pixmap(self._current_pattern(i))
        save_config(self.cfg)

    def _reset_pattern(self, i):
        self.cfg["patterns"][i]["path"] = None
        self.win.reload_images()
        self.win.apply_settings()
        self.pat_cards[i].preview.set_pixmap(self._current_pattern(i))
        save_config(self.cfg)

    def _edit_trigger(self, i):
        cur = self.cfg["patterns"][i].get("key") or ""
        value, ok = KeyCaptureDialog.capture(cur, self)
        if not ok:
            return
        self.cfg["patterns"][i]["key"] = value
        self.pat_cards[i].set_trigger(pretty_key(value))
        save_config(self.cfg)

    def _add_pattern(self):
        pats = self.cfg.get("patterns") or []
        if len(pats) >= MAX_PATTERNS:
            return
        pats.append({"key": "", "path": None})
        self.cfg["patterns"] = pats
        save_config(self.cfg)
        self.win.reload_images()
        self.win.apply_settings()
        self._rebuild_patterns()

    def _remove_pattern(self, i):
        pats = self.cfg.get("patterns") or []
        if 0 <= i < len(pats):
            pats.pop(i)
        self.cfg["patterns"] = pats
        save_config(self.cfg)
        self.win.reload_images()
        self.win.apply_settings()
        self._rebuild_patterns()

    # ---------- 预设
    def _summary(self):
        c = self.cfg
        names = {0.70: "小", 1.00: "中", 1.30: "大", 1.55: "特大"}
        try:
            size = names.get(round(float(c.get("scale", 1.0)), 2), "中")
        except Exception:
            size = "中"
        lv = int(c.get("shake", 2))
        shake = {0: "不跳", 1: "1 级", 2: "2 级", 3: "3 级"}.get(lv, "2 级")
        return tr("%s号 ・ %s跳动 ・ 按键停 %.1f 秒 ・ 最多 %d 个键帽") % (
            tr(size), tr(shake), float(c.get("key_fade", 2.0)),
            int(c.get("max_keys", 16)))

    def _save_current(self):
        self.cfg["preset"] = "自定义"
        for n, card in self.preset_cards.items():
            card.set_active(False)
        save_config(self.cfg)

    def _apply_preset(self, name):
        table = {
            "安静": {"scale": 0.70, "shake": 0, "key_fade": 1.0, "max_keys": 8},
            "标准": {"scale": 1.00, "shake": 2, "key_fade": 2.0, "max_keys": 16},
            "活泼": {"scale": 1.30, "shake": 3, "key_fade": 3.5, "max_keys": 22},
        }
        for k, val in table.get(name, {}).items():
            self.cfg[k] = val
        self.cfg["preset"] = name
        self.sync_all()
        self.win.apply_settings()
        save_config(self.cfg)

    # ---------- 说明书
    def _help(self):
        d = QDialog(self)
        d.setWindowTitle("说明书")
        d.setStyleSheet(QSS)
        d.resize(560, 460)
        v = QVBoxLayout(d)
        v.setContentsMargins(22, 18, 22, 18)
        v.setSpacing(10)

        title = QLabel("怎么用")
        title.setObjectName("h1")
        v.addWidget(title)

        text = QLabel(
            "· 打字就有反应：每按一个键，宠物跳一下，下面冒出一颗键帽。\n"
            "· 左键拖宠物换位置，右键出菜单。托盘图标双击也能打开设置。\n"
            "· 菜单里的「锁定位置」会把鼠标点击让出去，开了之后要在托盘里关。\n"
            "· 图像设置里三张图分别是静止、左手、右手；点「更换图片」换自己的图。\n"
            "· 图案 1~3 绑定一个键，按下那一刻换成那张图，1 秒半后回到正常。\n"
            "· 配置文件是程序旁边的 config.json，删掉就恢复默认。")
        text.setObjectName("desc")
        text.setWordWrap(True)
        v.addWidget(text)
        v.addStretch(1)

        b = QPushButton("知道了")
        b.setProperty("role", "dark")
        b.setCursor(Qt.PointingHandCursor)
        b.clicked.connect(d.accept)
        v.addWidget(b, 0, Qt.AlignRight)
        d.exec()
