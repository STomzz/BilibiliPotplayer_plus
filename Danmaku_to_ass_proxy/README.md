# BilibiliPotPlayer / Danmaku_to_ass_proxy

这个工具用于给 `BilibiliPotPlayer` 提供本地弹幕和字幕代理能力。

它启动一个本地 HTTP 服务，把 B 站 XML 弹幕转换成 ASS 字幕，并把站内普通字幕代理为 SRT，供 PotPlayer 通过插件配置加载。

## 文件

- `Danmaku_to_ass_proxy.py`: 主程序
- `config.ini`: 本地服务和 PotPlayer 启动配置
- `bilibili_config.json`: 弹幕样式、过滤、缓存和 ASS 保存配置
- `requirements.txt`: Python 依赖
- `build_windows.bat`: Windows 打包脚本
- `potplayer_launcher.py`: PotPlayer 与代理的生命周期启动器
- `launch_potplayer_hidden_proxy.bat`: 后台启动代理并打开 PotPlayer
- `launch_potplayer_console_proxy.bat`: 显示终端启动代理并打开 PotPlayer

## 启动

```bash
cd BilibiliPotPlayer-master/Danmaku_to_ass_proxy
python -m pip install -r requirements.txt
python Danmaku_to_ass_proxy.py
```

默认监听地址是 `http://127.0.0.1:5000`。

## 启动器

PotPlayer 插件脚本本身不能直接启动外部 Python 进程，所以“把 B 站链接粘给 PotPlayer 时再瞬时拉起代理”这件事，不能直接在 `MediaPlayParse - Bilibili.as` 里完成。

当前目录改成了启动器方案，不再推荐 Windows 开机自启。

可用启动器：

- `launch_potplayer_hidden_proxy.bat`
- `launch_potplayer_console_proxy.bat`

它们会：

- 检查代理是否已经在线
- 如果不在线，则自动启动代理
- 启动 PotPlayer
- 等待 PotPlayer 退出
- 自动关闭本次启动器拉起的代理

日常使用建议：

- 直接双击 `launch_potplayer_hidden_proxy.bat`

排查问题时建议：

- 使用 `launch_potplayer_console_proxy.bat`

## 接口

- `/subtitle?cid=<cid>`: 返回 ASS 弹幕字幕
- `/subtitle?url=<subtitle_url>`: 代理普通字幕并转为 SRT
- `/test/<cid>`: 预览 ASS 内容
- `/health`: 健康检查
- `/reload`: 重新加载 `config.ini` 和 `bilibili_config.json`

## 与 BilibiliPotPlayer 集成

确保 PotPlayer 使用的 `Media/PlayParse/Bilibili_Config.json` 里弹幕配置指向本地代理：

```json
{
  "danmaku": {
    "enable": true,
    "server": "http://127.0.0.1:5000",
    "useLocalProxy": true,
    "localProxy": "http://127.0.0.1:5000"
  }
}
```

## 配置说明

主要配置文件有两个：

- `config.ini`: 本地监听地址和 PotPlayer 启动行为
- `bilibili_config.json`: 弹幕样式、过滤、缓存和 ASS 保存策略

当前默认配置里：

- `assSave.enabled = false`

也就是默认不保存 ASS 文件。如果以后想保存，再把它打开并设置 `savePath`。

## 打包 Windows 可执行文件

在 Windows 机器上进入 `BilibiliPotPlayer-master\Danmaku_to_ass_proxy` 目录后，可以直接运行：

```bat
build_windows.bat
```

也可以手动执行：

```bash
python -m pip install -r requirements.txt pyinstaller
python -m PyInstaller --clean --noconfirm danmaku_to_ass_proxy.spec
```

打包输出文件是：

- `Danmaku_to_ass_proxy/dist/danmaku_to_ass_proxy.exe`
