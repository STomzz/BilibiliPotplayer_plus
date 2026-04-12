# Danmaku_to_ass_proxy

BilibiliPotPlayer 的弹幕代理服务，提供以下功能：

- 将 B 站 XML 弹幕转换为 ASS 字幕
- 代理站内普通字幕并转为 SRT
- 通过 HTTP API 提供给 PotPlayer 调用

## 演示

![演示](../PixPin_2026-04-12_16-07-39.gif)

## 文件

| 文件 | 说明 |
|------|------|
| `Danmaku_to_ass_proxy.py` | 主程序 |
| `config.ini` | 配置文件（所有配置集中在此） |
| `bilibili_config.json` | 弹幕样式、过滤配置 |
| `requirements.txt` | Python 依赖 |
| `bilibili_launcher_console.bat` | 启动器（显式终端） |
| `bilibili_launcher_silent.bat` | 启动器（隐藏终端） |
| `bilibili_launcher_debug.bat` | 启动器（调试） |
| `stop_service.bat` | 停止服务 |

## 快速启动

```bash
# 安装依赖
pip install -r requirements.txt

# 启动服务
python Danmaku_to_ass_proxy.py
```

默认监听 `http://127.0.0.1:5000`

## API 接口

| 接口 | 说明 |
|------|------|
| `GET /subtitle?cid=<cid>` | 返回 ASS 弹幕字幕 |
| `GET /subtitle?url=<url>` | 代理普通字幕并转为 SRT |
| `GET /test/<cid>` | 预览 ASS 内容 |
| `GET /health` | 健康检查 |
| `POST /reload` | 重新加载配置 |

## 配置

所有配置集中在 `config.ini`：

```ini
[PotPlayer]
Path = D:\Program Files\PotPlayer\PotPlayerMini64.exe

[Server]
Host = 127.0.0.1
Port = 5000

[Conda]
Environment = torch

[Bilibili]
Cookie = 

[Danmaku]
Enable = true
Font = Microsoft YaHei
FontSize = 30
Opacity = 0.8
DisplayArea = 0.8
StayTime = 15

[Launcher]
ProxyMode = console
TerminalProfile = Command Prompt
```

## 启动器说明

| 启动器 | 说明 |
|--------|------|
| `bilibili_launcher_console.bat` | 显示终端窗口，可查看日志 |
| `bilibili_launcher_silent.bat` | 后台运行，无窗口 |
| `bilibili_launcher_debug.bat` | 调试模式，详细输出 |

**切换方式**：将想要的启动器改名为 `bilibili_launcher.bat`

## 与 PotPlayer 插件配合

确保 `Media/PlayParse/Bilibili_Config.json` 中弹幕配置指向本地代理：

```json
{
  "danmaku": {
    "enable": true,
    "server": "http://127.0.0.1:5000"
  }
}
```