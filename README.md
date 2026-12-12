# Typyboo

一个贴在屏幕上的桌面打字宠物。敲键盘时它会跳一下，头顶（或脚边）实时显示刚按过的键。

![Typyboo](assets/basic.png)

> 名字取自「打字（typing）」+「邦布（Bangboo）」的谐音。和米哈游没有官方关系，纯个人用爱发电做的非商业项目。

## 功能

- **打字有反应**：每按一个键，宠物跳一下、换一张打字表情，按键条上冒出那颗键帽。
- **按键条可调**：显示高度、键条粗细、淡出速度、停留时间、显示数量、不透明度都能在设置面板里拖。
- **黑白自动识别**：按键条贴在头顶就采头顶上方的背景、贴在脚下就采脚下的背景，自动决定键帽用深色还是浅色。
- **位置自适应**：拖到屏幕下边，按键条自动跑到头顶，免得弹跳时头被截掉；拖回中间又回到脚下。
- **自定义图片**：静止、左手打字、右手打字、托盘图标，都能在「图像设置」里换。
- **图案可增删**：给「按下某键时换成那张图」的图案绑键，最多加 20 个，随时删。
- **三语界面**：中文 / English / 日本語，在基本设置里切，选中立即生效。
- **预设**：安静 / 标准 / 活泼三档，一键切换大小、跳动幅度和按键停留。
- **右键菜单**：置顶、锁定位置（鼠标穿透）、大小、打开设置、退出。

窗口默认一直显示在其他窗口上面，只在托盘留图标，不占任务栏。

## 运行

需要 Windows + Python 3.9 以上。

```bash
pip install -r requirements.txt
python main.py
```

或者双击 `run.bat`。想直接跑打包好的版本，用 `Typyboo.exe`（ releases 里下，或自己按下面打包）。

第一次启动会申请管理员权限——开了才能抓到以管理员身份运行的游戏里的按键。不提权也能用，只是在普通程序里打字有反应。

## 打包成 exe

用 PyInstaller，单文件 + 管理员权限启动：

```bash
pip install pyinstaller
pyinstaller --noconfirm --clean --onefile --windowed --uac-admin ^
  --name Typyboo --icon assets/app.ico ^
  --add-data "assets/basic.png;assets" ^
  --add-data "assets/left.png;assets" ^
  --add-data "assets/right.png;assets" ^
  --add-data "assets/pattern0.png;assets" ^
  --add-data "assets/pattern1.png;assets" ^
  --add-data "assets/pattern2.png;assets" ^
  --hidden-import app_menu --hidden-import ui_settings --hidden-import ui_shot --hidden-import i18n ^
  main.py
```

想进一步缩小体积，可以在 spec 里排除用不到的模块（numpy / pandas / QtWebEngine 等）并 drop 掉多余的 Qt 图片插件 DLL。

## 文件结构

| 文件 | 作用 |
| --- | --- |
| `main.py` | 主程序：窗口、宠物画布、按键条、键盘监听、配置读写 |
| `ui_settings.py` | 设置面板（基本 / 图像 / 预设三页） |
| `i18n.py` | 中 / 英 / 日界面文案对照 |
| `app_menu.py` | 右键菜单与托盘菜单 |
| `ui_shot.py` | 截图小工具，调试用 |
| `assets/` | 默认图片素材 |
| `run.bat` | 用 Python 启动源码 |

配置、自定义图片和日志都放在 `%LOCALAPPDATA%\Typyboo`，不写进程序目录，所以换版本不会丢设置。

## 素材说明

`assets/` 里的角色图片是 AI 生成的原创形象，随本项目一同发布。项目为非商业用途，不收取任何费用。

## 许可

见 [LICENSE](LICENSE)。
