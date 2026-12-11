# -*- coding: utf-8 -*-
"""截图小工具，只在调试时用。透明窗口单独存图看不清，铺一层浅色底。"""

from PySide6.QtGui import QColor, QImage, QPainter


def save_shot(widget, path):
    pm = widget.grab()
    img = pm.toImage().convertToFormat(QImage.Format.Format_ARGB32)
    canvas = QImage(img.size(), QImage.Format.Format_ARGB32)
    canvas.fill(QColor(246, 247, 249))
    p = QPainter(canvas)
    p.drawImage(0, 0, img)
    p.end()
    canvas.save(path)
    print("shot ->", path)
