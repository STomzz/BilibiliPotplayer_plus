# BilibiliPotPlayer

适用于 PotPlayer 的 Bilibili 插件，支持弹幕显示和字幕加载。

## 演示

![演示](PixPin_2026-04-12_16-07-39.gif)

---

## 完整安装步骤

### 前置要求

| 软件 | 说明 |
|------|------|
| PotPlayer | 已安装，需知道安装路径 |
| Python | 已安装，或通过 Conda 管理 |
| Conda | 可选，用于管理 Python 环境 |
| Windows Terminal | 用于显示弹幕代理日志 |

---

### 步骤 1：放置项目

将本项目放置在 PotPlayer 安装目录下的 `MyPlugin` 文件夹中：

```
{PotPlayer安装目录}\MyPlugin\BilibiliPotplayer\
```

**示例**：
```
D:\Program Files\PotPlayer\MyPlugin\BilibiliPotplayer\
```

**验证**：确保以下文件存在：
```
BilibiliPotplayer\
├── setup.bat
├── Danmaku_to_ass_proxy\
│   ├── Danmaku_to_ass_proxy.py
│   └── config.ini
├── Media\
│   ├── PlayParse\
│   └── UrlList\
└── tampermonkey\
```

---

### 步骤 2：安装 Python 依赖

打开终端，进入项目目录：

```cmd
cd D:\Program Files\PotPlayer\MyPlugin\BilibiliPotplayer\Danmaku_to_ass_proxy
```

**使用 Conda 环境**：
```cmd
conda activate torch
pip install -r requirements.txt
```

**不使用 Conda**：
```cmd
pip install -r requirements.txt
```

**验证**：运行以下命令检查 Flask 是否安装成功：
```cmd
python -c "import flask; print('Flask OK')"
```

---

### 步骤 3：修改配置文件

编辑 `Danmaku_to_ass_proxy\config.ini`：

```ini
[PotPlayer]
; PotPlayer 可执行文件路径（必须修改）
Path = D:\Program Files\PotPlayer\PotPlayerMini64.exe

[Server]
; 弹幕代理服务地址和端口
Host = 127.0.0.1
Port = 5000

[Conda]
; Conda 环境名称，不使用 Conda 则留空
Environment = torch

[Bilibili]
; B站 Cookie（可选，用于获取 1080P+ 视频）
; 获取方法：登录 B站 → F12 → Application → Cookies → 复制 SESSDATA 等字段
Cookie = 

[Danmaku]
; 弹幕显示设置
Enable = true
Font = Microsoft YaHei
FontSize = 30
Opacity = 0.8
DisplayArea = 0.8
StayTime = 15

[Launcher]
; 启动器设置
ProxyMode = console
TerminalProfile = Command Prompt
```

**必须修改的配置项**：
- `[PotPlayer] Path`：改为你的 PotPlayer 实际安装路径

---

### 步骤 4：运行一键配置

双击运行项目根目录下的 `setup.bat`

**预期输出**：
```
============================================
BilibiliPotPlayer - Setup
============================================

[1/5] Reading configuration from config.ini...
  PotPlayer Path: D:\Program Files\PotPlayer\PotPlayerMini64.exe
  Conda Environment: torch
  Server Port: 5000

[2/5] Checking PotPlayer installation...
  [OK] PotPlayer found

[3/5] Copying plugin files to PotPlayer Extension folder...
  [OK] MediaPlayParse - Bilibili.as
  [OK] Bilibili_Config.json
  [OK] MediaUrlList - Bilibili.as

[4/5] Configuring Bilibili cookie...
  [SKIP] Cookie not set in config.ini

[5/5] Registering bilibili-player:// protocol...
  [OK] Protocol registered

============================================
Setup completed successfully!
============================================
```

**如果失败**：
- 检查 `config.ini` 中 PotPlayer 路径是否正确
- 以管理员身份运行 `setup.bat`

---

### 步骤 5：配置 PotPlayer 插件

1. 打开 PotPlayer
2. 按 `F5` 打开设置
3. 进入 `扩展功能` → `媒体播放列表/项目`
4. 选择 `Bilibili`
5. 点击 `账户设置`
6. 将配置文件路径指向：
   ```
   {PotPlayer目录}\Extension\MediaPlayParse\Bilibili_Config.json
   ```
7. 点击确定

**验证**：点击测试按钮，如果能弹出账号信息说明配置正确。

---

### 步骤 6：安装油猴脚本

1. 在浏览器中安装 **Tampermonkey** 扩展
   - Chrome: [Tampermonkey](https://chrome.google.com/webstore/detail/tampermonkey/dhdgffkkebhmkfjojejmpbldlpmghml)
   - Firefox: [Tampermonkey](https://addons.mozilla.org/firefox/addon/tampermonkey/)
   - Edge: [Tampermonkey](https://microsoftedge.microsoft.com/addons/detail/tampermonkey/iikmkjmpaadaobahmaopooppjkbjbcfa)

2. 点击 Tampermonkey 图标 → `添加新脚本`

3. 粘贴 `tampermonkey\BilibiliPotPlayer.user.js` 的内容

4. 按 `Ctrl+S` 保存

**验证**：打开 B 站视频页面，右下角应该出现 PotPlayer 图标。

---

### 步骤 7：测试弹幕代理

1. 进入 `Danmaku_to_ass_proxy` 目录

2. 双击运行 `bilibili_launcher_debug.bat`

3. 观察 Windows Terminal 是否打开并显示：
   ```
   ==================================================
   Bilibili Launcher Debug
   ==================================================
   ...
   * Running on http://127.0.0.1:5000
   ```

4. 浏览器访问：`http://127.0.0.1:5000/health`
   - 应该返回 `OK`

---

### 步骤 8：测试完整流程

1. 打开任意 B 站视频页面（如 `https://www.bilibili.com/video/BVxxx`）

2. 点击右下角的 PotPlayer 图标

3. 观察：
   - 弹幕代理终端是否显示：
     ```
     ==================================================
     Processing danmaku for CID: xxx
     ```
   - PotPlayer 是否自动打开
   - 视频是否正常播放

4. 在 PotPlayer 中检查字幕菜单（右键 → 字幕）：
   - 应该有 `【弹幕】` 选项
   - 选择后应能看到弹幕

5. 按 `Alt+H` 可切换弹幕显示/隐藏

---

### 步骤 9：切换启动模式（可选）

项目提供三种启动模式：

| 启动器 | 说明 | 使用场景 |
|--------|------|----------|
| `bilibili_launcher_console.bat` | 显示终端窗口 | 日常使用，可查看日志 |
| `bilibili_launcher_silent.bat` | 后台运行 | 不想看到终端窗口 |
| `bilibili_launcher_debug.bat` | 详细输出 | 排查问题 |

**切换方式**：

将想要的启动器改名为 `bilibili_launcher.bat`，然后重新运行 `setup.bat`

---

### 步骤 10：停止服务

运行 `Danmaku_to_ass_proxy\stop_service.bat`，选择 `1` 停止服务。

---

## 配置说明

### config.ini 配置项

| 配置项 | 说明 | 默认值 |
|--------|------|--------|
| `[PotPlayer] Path` | PotPlayer 可执行文件路径 | - |
| `[Server] Host` | 弹幕代理服务地址 | 127.0.0.1 |
| `[Server] Port` | 弹幕代理服务端口 | 5000 |
| `[Conda] Environment` | Conda 环境名称 | torch |
| `[Bilibili] Cookie` | B站 Cookie | - |
| `[Danmaku] Enable` | 是否启用弹幕 | true |
| `[Danmaku] Font` | 弹幕字体 | Microsoft YaHei |
| `[Danmaku] FontSize` | 弹幕字号 | 30 |
| `[Danmaku] Opacity` | 弹幕不透明度 | 0.8 |
| `[Danmaku] DisplayArea` | 弹幕显示区域 | 0.8 |
| `[Danmaku] StayTime` | 弹幕停留时间（秒） | 15 |
| `[Launcher] ProxyMode` | 启动模式 | console |
| `[Launcher] TerminalProfile` | Windows Terminal 配置名称 | Command Prompt |

---

## 目录结构

```
BilibiliPotplayer/
├── setup.bat                          # 一键配置脚本
├── README.md                          # 说明文档
├── PixPin_2026-04-12_16-07-39.gif     # 演示动图
├── Danmaku_to_ass_proxy/              # 弹幕代理服务
│   ├── Danmaku_to_ass_proxy.py        # 主程序
│   ├── config.ini                     # 配置文件
│   ├── bilibili_config.json           # 弹幕样式配置
│   ├── requirements.txt               # Python 依赖
│   ├── bilibili_launcher_console.bat  # 启动器（显式终端）
│   ├── bilibili_launcher_silent.bat   # 启动器（隐藏终端）
│   ├── bilibili_launcher_debug.bat    # 启动器（调试）
│   └── stop_service.bat               # 停止服务
├── Media/                             # PotPlayer 插件
│   ├── PlayParse/
│   │   ├── MediaPlayParse - Bilibili.as
│   │   └── Bilibili_Config.json
│   └── UrlList/
│       └── MediaUrlList - Bilibili.as
└── tampermonkey/                      # 油猴脚本
    └── BilibiliPotPlayer.user.js
```

---

## 常见问题

### 弹幕不显示

1. 检查弹幕代理是否运行：访问 `http://127.0.0.1:5000/health`
2. 在 PotPlayer 中按 `Alt+H` 切换弹幕显示
3. 检查字幕菜单中是否有 `【弹幕】` 选项
4. 确认 `Bilibili_Config.json` 中 `danmaku.enable` 为 `true`

### PotPlayer 无法解析视频

1. 确认 Cookie 已正确配置
2. 完全重启 PotPlayer
3. 检查网络连接

### 点击油猴按钮无反应

1. 确认已运行 `setup.bat`
2. 确认协议已注册：在运行对话框（Win+R）输入 `bilibili-player://test` 测试
3. 检查 `bilibili_launcher.bat` 是否存在

### 终端闪退

1. 使用 `bilibili_launcher_debug.bat` 查看错误信息
2. 检查 Python 环境是否正确配置
3. 检查 Flask 是否已安装

---

## 参考项目

- 原始项目：[chen310/BilibiliPotPlayer](https://github.com/chen310/BilibiliPotPlayer)
