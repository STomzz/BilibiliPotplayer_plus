# BilibiliPotPlayer

适用于 PotPlayer 的 Bilibili 插件。当前目录已经合并了一个本地弹幕代理 `Danmaku_to_ass_proxy/`，用于把 B 站 XML 弹幕实时转换成 ASS 字幕，并通过 `http://127.0.0.1:5000` 提供给 PotPlayer。

## 参考项目

- 原始 PotPlayer 插件项目：`chen310/BilibiliPotPlayer`
- 项目地址：https://github.com/chen310/BilibiliPotPlayer
- 当前 README 的说明结构和展示思路也参考了原项目 README，原项目中的安装说明和截图示例更完整。

## 目录

- `Media/PlayParse`: PotPlayer 的 B 站解析脚本
- `Media/UrlList`: PotPlayer 的 B 站地址列表脚本
- `Danmaku_to_ass_proxy/`: 本地弹幕和字幕代理

## 当前推荐用法

目标效果是：

- 把 B 站链接直接粘贴到 PotPlayer
- PotPlayer 自动解析视频地址
- PotPlayer 同时自动加载弹幕和站内字幕

完整链路由两部分组成：

- `Media/PlayParse` 和 `Media/UrlList` 负责让 PotPlayer 认识 B 站链接
- `Danmaku_to_ass_proxy/` 负责把 `cid` 对应的弹幕转换为 ASS 字幕，并代理普通字幕

## 1. 启动本地弹幕代理

```bash
cd Danmaku_to_ass_proxy
python -m pip install -r requirements.txt
python Danmaku_to_ass_proxy.py
```

默认地址是 `http://127.0.0.1:5000`。

可用检查：

- `http://127.0.0.1:5000/health`

默认行为：

- 实时生成 ASS 弹幕并返回给 PotPlayer
- 代理站内普通字幕并转成 SRT
- 默认不保存 ASS 文件到本地磁盘

## 启动器方案

PotPlayer 的这套脚本接口本身没有可用的“启动外部进程”能力，所以不能在你把 B 站链接粘贴进去的那一刻，由 `MediaPlayParse - Bilibili.as` 直接拉起 Python 代理。
使用以下启动器之一：

- `Danmaku_to_ass_proxy/launch_potplayer_hidden_proxy.bat`
- `Danmaku_to_ass_proxy/launch_potplayer_console_proxy.bat`

行为是：

- 启动器先检查本地代理是否在线
- 如果不在线，则自动启动代理
- 然后启动 PotPlayer
- 当本次启动的 PotPlayer 退出时，启动器会自动关闭它自己拉起的代理

两种模式的区别：

- `hidden`: 代理后台运行，不显示终端窗口
- `console`: 代理显示终端输出，便于排查问题

推荐日常使用 `launch_potplayer_hidden_proxy.bat`。

## 2. 安装 PotPlayer 插件文件

把以下文件复制到 `{PotPlayer 安装路径}\Extension\Media\PlayParse`：

- `Media/PlayParse/MediaPlayParse - Bilibili.as`
- `Media/PlayParse/Bilibili_Config.json`

把以下文件复制到 `{PotPlayer 安装路径}\Extension\Media\UrlList`：

- `Media/UrlList/MediaUrlList - Bilibili.as`

## 3. 在 PotPlayer 里指定配置文件

打开 PotPlayer，按 `F5`，进入 `扩展功能` 下的 `媒体播放列表/项目`，选择 `Bilibili`，打开 `账户设置`，把配置文件路径指向刚复制过去的 `Bilibili_Config.json`，例如：

```text
D:\DAUM\PotPlayer\Extension\Media\PlayParse\Bilibili_Config.json
```

每次修改完配置文件，通常都要完全重启 PotPlayer 才能生效。

如果你要使用这个仓库内置的本地弹幕代理，请确认复制过去的 `Bilibili_Config.json` 至少包含：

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

如果填写了 Cookie，点击测试按钮能弹出账号信息，就说明插件配置正常。

## 4. 使用方法

把 Bilibili 链接拖到 PotPlayer，或者按 `Ctrl+U` 粘贴 Bilibili 链接即可播放。

正常情况下会同时出现：

- `【弹幕】...`
- `【字幕】...`

如果播放时没看到弹幕，可以先试：

- 按一次 `Alt+H`
- 在 PotPlayer 的字幕菜单里手动切换到 `【弹幕】...`

## 常见问题

### 只播放视频，没有弹幕

先检查：

- 本地代理是否仍在运行
- `http://127.0.0.1:5000/health` 是否能打开
- PotPlayer 是否已经完全重启
- 字幕菜单里是否存在 `【弹幕】...`

### ASS 文件必须保存吗

不必须。

当前默认配置就是不保存 ASS 文件，只做实时显示。如果以后想保存，可以修改：

- `Danmaku_to_ass_proxy/bilibili_config.json`

把 `assSave.enabled` 改成 `true`，并设置一个真实存在的目录。
