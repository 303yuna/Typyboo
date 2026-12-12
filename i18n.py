# -*- coding: utf-8 -*-
"""界面文案的中 / 日 / 英三语对照。

key 是中文原文（代码里照常写中文），value 是另外两种语言。
中文模式下原样返回，所以不加语言选项时界面跟以前完全一样。
"""

LANGS = [("中文", "zh"), ("English", "en"), ("日本語", "ja")]
_LANG = "zh"

# 中文原文 -> (英文, 日文)
T = {
    # 通用
    "Typyboo - 设置": ("Typyboo - Settings", "Typyboo - 設定"),
    "基本设置": ("Basic", "基本設定"),
    "图像设置": ("Images", "画像設定"),
    "预设设置": ("Presets", "プリセット設定"),
    "更改的设置会立即生效并自动保存。": (
        "Changes apply instantly and save automatically.",
        "変更は即時に適用され、自動保存されます。"),
    "以管理员身份重启": ("Restart as Admin", "管理者として再起動"),
    "关闭": ("Close", "閉じる"),
    "大小": ("Size", "サイズ"),
    "跳动": ("Bounce", "跳ね方"),
    "Q 弹": ("Jelly", "ぷるぷる"),
    "重置位置": ("Reset Position", "位置をリセット"),
    "始终置顶": ("Always on Top", "常に最前面"),
    "一直显示在其他窗口上面。": (
        "Always shown above other windows.", "他のウィンドウより常に前面に表示します。"),
    "锁定位置": ("Lock Position", "位置を固定"),
    "打开后位置锁定且鼠标的操作不会受到遮挡。": (
        "Locks the position and lets mouse input pass through.",
        "位置を固定し、マウス操作を透過します。"),
    "开机自动运行": ("Start on Boot", "起動時に自動実行"),
    "显示按过的键": ("Show Keys", "押したキーを表示"),
    "按下发亮，松开慢慢淡掉。": (
        "Lights up on press, fades out on release.",
        "押すと光り、離すと徐々に薄くなります。"),
    "淡出速度": ("Fade Speed", "フェード速度"),
    "淡出间隔": ("Fade Delay", "フェードまでの時間"),
    "不透明度": ("Opacity", "不透明度"),
    "离头顶距离": ("Gap Above Head", "頭上との間隔"),
    "键条粗细": ("Key Bar Height", "キー表示の高さ"),
    "显示数量": ("Key Count", "表示するキーの数"),
    "语言": ("Language", "言語"),
    "默认": ("Default", "デフォルト"),
    "更换": ("Change", "変更"),
    "自定义": ("Custom", "カスタム"),
    "删除": ("Remove", "削除"),
    "触发：": ("Key: ", "トリガー："),
    "未绑定": ("Unbound", "未設定"),

    # 图像页
    "基本": ("Base", "基本"),
    "静止时": ("Idle", "待機時"),
    "左手": ("Left Hand", "左手"),
    "打字中（左手）": ("Typing (Left)", "入力中（左手）"),
    "右手": ("Right Hand", "右手"),
    "打字中（右手）": ("Typing (Right)", "入力中（右手）"),
    "图标": ("Icon", "アイコン"),
    "图案列表": ("Patterns", "パターン"),
    "＋ 添加图案": ("＋ Add Pattern", "＋ パターン追加"),
    "图案 %d": ("Pattern %d", "パターン %d"),
    "每个图案绑一个键，按下的那一刻换成那张图。": (
        "Bind a key to each pattern; the image changes the moment you press it.",
        "各パターンにキーを割り当てると、押した瞬間に画像が切り替わります。"),
    "换图会复制到程序目录，按透明边裁齐再缩放。": (
        "New images are copied into the app folder, trimmed and scaled.",
        "画像はアプリ内にコピーされ、透明部分を揃えて拡大縮小されます。"),
    "三张主图最好同尺寸、同姿势，切换才不跳。": (
        "Keep the three main images the same size and pose to avoid jumps.",
        "三つのメイン画像は同じサイズ・姿勢にすると切り替えが自然です。"),

    # 预设页
    "挑一个现成的组合，点一下就用上。之后还能在基本设置里细调。": (
        "Pick a ready-made set; you can fine-tune it later in Basic.",
        "既成のセットを選んでください。後で基本設定から細かく調整できます。"),
    "安静": ("Quiet", "静か"),
    "小号、不跳，按键只停 1 秒。开视频、写文档时用。": (
        "Small, no bounce, keys stay 1 second. Good for video and writing.",
        "小さめ・跳ねない・キーは1秒。動画視聴や文書作成に。"),
    "小 ・ 不跳 ・ 1 秒 ・ 8 个": (
        "Small ・ No bounce ・ 1s ・ 8 keys",
        "小 ・ 跳ねない ・ 1秒 ・ 8個"),
    "标准": ("Standard", "標準"),
    "中号、2 级跳动、按键停 2 秒。日常就用这个。": (
        "Medium, level 2 bounce, keys stay 2 seconds. Good for everyday use.",
        "中くらい・跳ね方2・キーは2秒。普段使いに。"),
    "中 ・ 2 级 ・ 2 秒 ・ 16 个": (
        "Medium ・ Lv.2 ・ 2s ・ 16 keys",
        "中 ・ 2段階 ・ 2秒 ・ 16個"),
    "活泼": ("Lively", "活発"),
    "大号、3 级跳动、按键停 3.5 秒，露出一大排键帽。": (
        "Large, level 3 bounce, keys stay 3.5 seconds with a long row of keycaps.",
        "大きめ・跳ね方3・キーは3.5秒。キーキャップがたくさん並びます。"),
    "大 ・ 3 级 ・ 3.5 秒 ・ 22 个": (
        "Large ・ Lv.3 ・ 3.5s ・ 22 keys",
        "大 ・ 3段階 ・ 3.5秒 ・ 22個"),
    "当前组合": ("Current", "現在の設定"),
    "把这些存成我的默认": ("Save as My Default", "自分のデフォルトに保存"),

    # 权限提示
    "以管理员权限启动，游戏里的按键也能抓到。": (
        "Running as admin: keys in games can be detected too.",
        "管理者権限で起動中：ゲーム内のキーも検出できます。"),
    "普通权限，游戏以管理员运行时抓不到按键。": (
        "Normal privileges: keys can't be detected in admin-run games.",
        "通常権限では、管理者で動くゲームのキーは検出できません。"),

    # 对话框
    "挑一张图": ("Choose an image", "画像を選択"),
    "绑定触发键": ("Bind Trigger Key", "トリガーキーを設定"),
    "填一个键：字母直接写（A），或者写 Enter / Space / Tab / ⌫ / ? / ↑ …\n"
    "Shift + / 这种组合填 ? 就行。留空表示不绑定。": (
        "Enter a key: a letter (A), or Enter / Space / Tab / ⌫ / ? / ↑ …\n"
        "For Shift + / just write ?. Leave blank to unbind.",
        "キーを入力：文字（A）、または Enter / Space / Tab / ⌫ / ? / ↑ …\n"
        "Shift + / は ? と入力。空欄で解除します。"),

    # 档位名
    "小": ("Small", "小"),
    "中": ("Medium", "中"),
    "大": ("Large", "大"),
    "特大": ("Huge", "特大"),
    "无": ("Off", "なし"),
    "不跳": ("No bounce", "跳ねない"),
    "1 级": ("Lv.1", "1段階"),
    "2 级": ("Lv.2", "2段階"),
    "3 级": ("Lv.3", "3段階"),
    "级": ("Lv.", "段階"),
    "号": ("", ""),
    "键帽": (" keys", "個"),
    "按键停 ": ("keys stay ", "キーは"),
    "秒": ("s", "秒"),
    " 秒": ("s", "秒"),
    "图案列表 (%d/%d)": ("Patterns (%d/%d)", "パターン (%d/%d)"),
    " ・ 最多 ": (" ・ max ", " ・ 最大 "),
    "跳动": (" bounce", "跳ね"),
    " ・ 按键停 ": (" ・ keys stay ", " ・ キーは"),
    " ・ ": (" ・ ", " ・ "),
    "%s号 ・ %s跳动 ・ 按键停 %.1f 秒 ・ 最多 %d 个键帽": (
        "%s ・ %s bounce ・ keys stay %.1fs ・ max %d keycaps",
        "%s ・ %s跳ね ・ キーは %.1f秒 ・ 最大 %d個"),

    # 说明书
    "说明书": ("Guide", "説明書"),
    "怎么用": ("How to Use", "使い方"),
    "知道了": ("Got it", "わかりました"),
    "· 打字就有反应：每按一个键，宠物跳一下，下面冒出一颗键帽。\n"
    "· 左键拖宠物换位置，右键出菜单。托盘图标双击也能打开设置。\n"
    "· 菜单里的「锁定位置」会把鼠标点击让出去，开了之后要在托盘里关。\n"
    "· 图像设置里三张图分别是静止、左手、右手；点「更换图片」换自己的图。\n"
    "· 图案 1~3 绑定一个键，按下那一刻换成那张图，1 秒半后回到正常。\n"
    "· 配置文件是程序旁边的 config.json，删掉就恢复默认。": (
        "· Just type: every keystroke makes the pet bounce and shows a keycap.\n"
        "· Left-drag to move, right-click for the menu. Double-click the tray icon for settings.\n"
        "· \"Lock Position\" lets clicks pass through; turn it off from the tray.\n"
        "· In Images you get Base / Left / Right; press Change to use your own.\n"
        "· Bind a key to a pattern: that image shows while the key is pressed.\n"
        "· config.json sits next to the app; delete it to restore defaults.",
        "· タイピングするだけで、キーを押すたびにペットが跳ね、キーキャップが出ます。\n"
        "· 左ドラッグで移動、右クリックでメニュー。トレイアイコンのダブルクリックでも設定が開きます。\n"
        "· 「位置を固定」はクリックを透過します。解除はトレイから。\n"
        "· 画像設定の三つは待機・左手・右手。「変更」で自分の画像に替えられます。\n"
        "· パターンにキーを割り当てると、押している間その画像になります。\n"
        "· config.json はアプリの隣にあります。削除すると初期設定に戻ります。"),

    # 右键菜单
    "设置…": ("Settings…", "設定…"),
    "以管理员身份重启（游戏里抓按键）": (
        "Restart as Admin (detect keys in games)",
        "管理者として再起動（ゲームのキーを検出）"),
    "显示按键条": ("Show Key Bar", "キー表示"),
    "退出": ("Quit", "終了"),

    # 弹窗
    "已经有一只在跑了，看屏幕右下角。": (
        "One is already running — check the bottom-right corner.",
        "すでに起動中です。画面右下を見てください。"),
    "assets 里没有图片，至少要 basic.png": (
        "No images in assets — at least basic.png is required.",
        "assets に画像がありません。basic.png は必須です。"),
    "开机启动设置失败:": ("Failed to set autostart:", "自動起動の設定に失敗:"),
    "复制图片失败:": ("Failed to copy image:", "画像のコピーに失敗:"),
}


def set_lang(code):
    global _LANG
    _LANG = code if code in ("zh", "en", "ja") else "zh"


def current_lang():
    return _LANG


def tr(text):
    """把中文原文翻成当前语言。查不到就原样返回。"""
    if _LANG == "zh" or not text:
        return text
    row = T.get(text)
    if not row:
        return text
    return row[0] if _LANG == "en" else row[1]


def apply_i18n(widget):
    """递归遍历控件树，把能翻译的文字换成当前语言。

    只在文字命中字典时替换；没命中的保持原文，避免误伤数值和动态文本。
    """
    from PySide6.QtWidgets import (QAbstractButton, QLabel, QMenu,
                                   QWidget, QComboBox)
    from PySide6.QtGui import QAction
    if _LANG == "zh":
        return
    if isinstance(widget, (QAction,)):
        widget.setText(tr(widget.text()))
    if isinstance(widget, QComboBox):
        for i in range(widget.count()):
            widget.setItemText(i, tr(widget.itemText(i)))
    if isinstance(widget, (QLabel, QAbstractButton)) and not isinstance(widget, QComboBox):
        txt = widget.text()
        new = tr(txt)
        if new != txt:
            widget.setText(new)
    if isinstance(widget, QWidget) or isinstance(widget, QMenu):
        for child in widget.findChildren(QWidget):
            if child is widget:
                continue
            if isinstance(child, (QLabel, QAbstractButton, QComboBox)):
                txt = child.text() if not isinstance(child, QComboBox) else None
                if isinstance(child, QComboBox):
                    for i in range(child.count()):
                        child.setItemText(i, tr(child.itemText(i)))
                elif txt:
                    new = tr(txt)
                    if new != txt:
                        child.setText(new)
        for act in widget.findChildren(QAction):
            act.setText(tr(act.text()))
