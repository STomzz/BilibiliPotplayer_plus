# -*- coding: utf-8 -*-
"""
Bilibili danmaku to ASS proxy for PotPlayer.

This service is intended to work alongside chen310/BilibiliPotPlayer.
It exposes a local HTTP endpoint that converts Bilibili XML danmaku into
ASS subtitles so PotPlayer can load them during playback.
"""

from __future__ import annotations

import configparser
import html
import json
import logging
import os
import re
import subprocess
import threading
import time
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from urllib.parse import urlparse

import requests
from flask import Flask, Response, jsonify, request


BASE_DIR = Path(__file__).resolve().parent
CONFIG_INI_PATH = BASE_DIR / "config.ini"
BILIBILI_CONFIG_PATH = BASE_DIR / "bilibili_config.json"


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.StreamHandler(),
    ],
)
logger = logging.getLogger(__name__)

app = Flask(__name__)


def _to_bool(value: object, default: bool = False) -> bool:
    if isinstance(value, bool):
        return value
    if value is None:
        return default
    return str(value).strip().lower() in {"1", "true", "yes", "on"}


def _clamp_float(value: object, default: float, minimum: float, maximum: float) -> float:
    try:
        result = float(value)
    except (TypeError, ValueError):
        return default
    return max(minimum, min(maximum, result))


def _clamp_int(value: object, default: int, minimum: int, maximum: int) -> int:
    try:
        result = int(value)
    except (TypeError, ValueError):
        return default
    return max(minimum, min(maximum, result))


class ProxySettings:
    def __init__(self, config_path: Path, bilibili_config_path: Path):
        self.config_path = config_path
        self.bilibili_config_path = bilibili_config_path
        self.config = configparser.ConfigParser()
        self.bilibili_config: Dict[str, object] = {}
        self.reload()

    def reload(self) -> None:
        self._load_ini()
        self._load_bilibili_config()

    def _load_ini(self) -> None:
        self.config = configparser.ConfigParser()
        if self.config_path.exists():
            self.config.read(self.config_path, encoding="utf-8")
        else:
            self.config.read_dict(
                {
                    "Server": {"Host": "127.0.0.1", "Port": "5000", "Debug": "false"},
                    "PotPlayer": {
                        "Path": r"D:\Program Files\Pure Codec\x64\PotPlayerMini64.exe",
                        "AutoLaunch": "false",
                    },
                }
            )
            with self.config_path.open("w", encoding="utf-8") as fh:
                self.config.write(fh)
            logger.info("已创建默认配置文件: %s", self.config_path)

    def _load_bilibili_config(self) -> None:
        if not self.bilibili_config_path.exists():
            self.bilibili_config = {}
            return
        try:
            self.bilibili_config = json.loads(self.bilibili_config_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            logger.warning("读取 Bilibili_Config.json 失败: %s", exc)
            self.bilibili_config = {}

    def get(self, section: str, option: str, default: Optional[str] = None) -> Optional[str]:
        if self.config.has_option(section, option):
            return self.config.get(section, option)
        return default

    @property
    def host(self) -> str:
        return self.get("Server", "Host", "127.0.0.1") or "127.0.0.1"

    @property
    def port(self) -> int:
        return _clamp_int(self.get("Server", "Port", "5000"), 5000, 1, 65535)

    @property
    def debug(self) -> bool:
        return _to_bool(self.get("Server", "Debug", "false"))

    @property
    def potplayer_path(self) -> str:
        return self.get(
            "PotPlayer",
            "Path",
            r"D:\Program Files\Pure Codec\x64\PotPlayerMini64.exe",
        ) or r"D:\Program Files\Pure Codec\x64\PotPlayerMini64.exe"

    @property
    def auto_launch_potplayer(self) -> bool:
        return _to_bool(self.get("PotPlayer", "AutoLaunch", "false"))

    @property
    def danmaku_defaults(self) -> Dict[str, object]:
        danmaku = self.bilibili_config.get("danmaku") or {}
        return {
            "font": danmaku.get("font", "微软雅黑"),
            "font_size": danmaku.get("fontSize", 40.0),
            "alpha": danmaku.get("opacity", 0.8),
            "display_area": danmaku.get("displayArea", 0.8),
            "duration_marquee": danmaku.get("stayTime", 15.0),
            "duration_still": danmaku.get("stayTime", 15.0),
        }

    @property
    def proxy_defaults(self) -> Dict[str, object]:
        danmaku_proxy = self.bilibili_config.get("danmakuProxy") or {}
        return {
            "filter_enabled": _to_bool(danmaku_proxy.get("filterEnabled", True), True),
            "block_patterns": danmaku_proxy.get("blockPatterns", []),
            "max_length": danmaku_proxy.get("maxLength", 30),
            "cache_ttl": danmaku_proxy.get("cacheTTL", 3600),
            "backup_sources": danmaku_proxy.get(
                "backupSources",
                [
                    "https://api.bilibili.com/x/v1/dm/list.so?oid={cid}",
                    "https://comment.bilibili.com/{cid}.xml",
                ],
            ),
        }

    @property
    def ass_save_defaults(self) -> Dict[str, object]:
        ass_save = self.bilibili_config.get("assSave") or {}
        return {
            "enabled": _to_bool(ass_save.get("enabled", False)),
            "save_path": ass_save.get("savePath", ""),
            "cache_enabled": _to_bool(ass_save.get("cacheEnabled", False)),
        }


settings = ProxySettings(CONFIG_INI_PATH, BILIBILI_CONFIG_PATH)


@dataclass(frozen=True)
class DanmakuItem:
    time: float
    mode: int
    size: int
    color: int
    timestamp: int
    pool: int
    sender: str
    item_id: str
    text: str


class DanmakuToASSConverter:
    def __init__(self, proxy_settings: ProxySettings):
        self.settings = proxy_settings
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
                ),
                "Referer": "https://www.bilibili.com",
            }
        )
        self._ass_cache: Dict[Tuple[str, str], Tuple[float, str]] = {}

    def _make_cache_key(self, cid: str, params: Dict[str, object]) -> Tuple[str, str]:
        normalized = json.dumps(params, ensure_ascii=False, sort_keys=True)
        return cid, normalized

    def get_ass_for_cid(self, cid: str, params: Dict[str, object]) -> str:
        cache_ttl = _clamp_int(self.settings.proxy_defaults["cache_ttl"], 3600, 0, 86400)
        cache_key = self._make_cache_key(cid, params)
        cached = self._ass_cache.get(cache_key)
        now = time.time()
        if cached and cache_ttl > 0 and now - cached[0] <= cache_ttl:
            logger.info("命中ASS缓存 - CID: %s", cid)
            return cached[1]

        xml_danmaku = self.fetch_xml_danmaku(cid)
        if not xml_danmaku:
            return self._empty_ass(params)

        ass = self.xml_to_ass(xml_danmaku, params)
        if cache_ttl > 0:
            self._ass_cache[cache_key] = (now, ass)
        return ass

    def fetch_xml_danmaku(self, cid: str) -> str:
        sources = self.settings.proxy_defaults["backup_sources"]
        if not isinstance(sources, list) or not sources:
            sources = ["https://api.bilibili.com/x/v1/dm/list.so?oid={cid}"]

        for template in sources:
            url = str(template).format(cid=cid)
            try:
                logger.info("获取弹幕XML: %s", url)
                response = self.session.get(url, timeout=10)
                if response.status_code != 200 or not response.content:
                    logger.warning("弹幕源失败 [%s]: HTTP %s", url, response.status_code)
                    continue
                content = response.content.decode("utf-8", errors="ignore")
                if "<d p=" in content:
                    logger.info("成功获取XML弹幕，弹幕数: %s", content.count("<d p="))
                    return content
                logger.warning("弹幕源返回内容不包含弹幕 [%s]", url)
            except requests.RequestException as exc:
                logger.warning("请求弹幕源失败 [%s]: %s", url, exc)
        return ""

    def fetch_remote_subtitle(self, subtitle_url: str) -> str:
        if not subtitle_url:
            return ""
        parsed = urlparse(subtitle_url)
        if parsed.scheme not in {"http", "https"}:
            logger.warning("非法字幕URL: %s", subtitle_url)
            return ""
        try:
            logger.info("获取远程字幕: %s", subtitle_url)
            response = self.session.get(subtitle_url, timeout=10)
            response.raise_for_status()
        except requests.RequestException as exc:
            logger.warning("获取远程字幕失败: %s", exc)
            return ""

        content_type = response.headers.get("Content-Type", "")
        text = response.text
        if "json" in content_type or text.lstrip().startswith("{"):
            return self._json_subtitle_to_srt(text)
        return text

    def xml_to_ass(self, xml_content: str, params: Dict[str, object]) -> str:
        try:
            font = str(params.get("font", "微软雅黑"))
            font_size = _clamp_float(params.get("font_size", 25), 25.0, 8.0, 120.0)
            alpha = _clamp_float(params.get("alpha", 0.8), 0.8, 0.0, 1.0)
            display_area = _clamp_float(params.get("display_area", 0.8), 0.8, 0.1, 1.0)
            duration_marquee = _clamp_float(
                params.get("duration_marquee", 15), 15.0, 1.0, 60.0
            )
            duration_still = _clamp_float(params.get("duration_still", 15), 15.0, 1.0, 60.0)
            danmaku_list = self._parse_xml_danmaku(xml_content)
            if not danmaku_list:
                return self._empty_ass(params)
            ass_content = self._generate_ass(
                danmaku_list,
                font,
                font_size,
                alpha,
                display_area,
                duration_marquee,
                duration_still,
            )
            self._persist_ass_if_needed(ass_content)
            logger.info("生成ASS字幕，弹幕数: %s，长度: %s", len(danmaku_list), len(ass_content))
            return ass_content
        except Exception as exc:
            logger.error("XML转ASS失败: %s", exc, exc_info=True)
            return self._empty_ass(params)

    def _parse_xml_danmaku(self, xml_content: str) -> List[DanmakuItem]:
        try:
            root = ET.fromstring(xml_content)
        except ET.ParseError as exc:
            logger.error("解析XML失败: %s", exc)
            return []

        filter_enabled = bool(self.settings.proxy_defaults["filter_enabled"])
        block_patterns = self.settings.proxy_defaults["block_patterns"]
        max_length = _clamp_int(self.settings.proxy_defaults["max_length"], 30, 1, 300)
        compiled_patterns = []
        if filter_enabled and isinstance(block_patterns, list):
            for pattern in block_patterns:
                try:
                    compiled_patterns.append(re.compile(str(pattern), re.IGNORECASE))
                except re.error as exc:
                    logger.warning("忽略非法过滤规则 %s: %s", pattern, exc)

        danmaku_list: List[DanmakuItem] = []
        for node in root.findall("d"):
            p_attr = node.attrib.get("p", "")
            parts = p_attr.split(",")
            if len(parts) < 8:
                continue
            text = (node.text or "").strip()
            if not text:
                continue
            if len(text) > max_length:
                continue
            if compiled_patterns and any(pattern.search(text) for pattern in compiled_patterns):
                continue
            try:
                danmaku_list.append(
                    DanmakuItem(
                        time=float(parts[0]),
                        mode=int(parts[1]),
                        size=int(parts[2]),
                        color=int(parts[3]),
                        timestamp=int(parts[4]),
                        pool=int(parts[5]),
                        sender=parts[6],
                        item_id=parts[7],
                        text=text,
                    )
                )
            except (TypeError, ValueError):
                continue

        logger.info("解析到 %s 条弹幕", len(danmaku_list))
        return danmaku_list

    def _generate_ass(
        self,
        danmaku_list: List[DanmakuItem],
        font: str,
        font_size: float,
        alpha: float,
        display_area: float,
        duration_marquee: float,
        duration_still: float,
    ) -> str:
        ass_header = f"""[Script Info]
; Script generated by Bilibili Danmaku to ASS Proxy
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
ScaledBorderAndShadow: yes
Collisions: Normal

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: DanmakuScroll,{font},{font_size},&H00FFFFFF,&H000000FF,&H00000000,&H32000000,0,0,0,0,100,100,0,0,1,1.2,0.6,8,10,10,10,1
Style: DanmakuTop,{font},{font_size},&H00FFFFFF,&H000000FF,&H00000000,&H32000000,0,0,0,0,100,100,0,0,1,1.2,0.6,8,10,10,10,1
Style: DanmakuBottom,{font},{font_size},&H00FFFFFF,&H000000FF,&H00000000,&H32000000,0,0,0,0,100,100,0,0,1,1.2,0.6,2,10,10,10,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

        ass_lines = [ass_header]
        display_height = int(1080 * display_area)
        y_start = int((1080 - display_height) / 2)
        y_end = y_start + display_height

        danmaku_list = sorted(danmaku_list, key=lambda item: item.time)
        density_limit = 15
        max_time = max((item.time for item in danmaku_list), default=0.0)
        danmaku_per_second = len(danmaku_list) / max(1.0, max_time)
        keep_interval = 1
        if danmaku_per_second > density_limit:
            keep_ratio = density_limit / danmaku_per_second
            keep_interval = max(1, int(round(1 / keep_ratio)))
            logger.info("弹幕过密，抽样间隔: %s", keep_interval)

        track_height = max(24, int(font_size * 1.5))
        num_tracks = max(1, (y_end - y_start) // track_height)
        track_occupied = [0.0] * num_tracks

        top_area_height = 200
        top_track_height = max(24, int(font_size * 1.2))
        num_top_tracks = max(1, top_area_height // top_track_height)
        top_track_occupied = [0.0] * num_top_tracks
        top_y_start = 50

        bottom_area_height = 200
        bottom_track_height = max(24, int(font_size * 1.2))
        num_bottom_tracks = max(1, bottom_area_height // bottom_track_height)
        bottom_track_occupied = [0.0] * num_bottom_tracks
        bottom_y_start = 1080 - bottom_area_height - 50

        transparency = int((1 - alpha) * 255)

        for index, danmaku in enumerate(danmaku_list):
            if keep_interval > 1 and index % keep_interval != 0:
                continue

            text = self._escape_ass_text(danmaku.text)
            start_time = self._seconds_to_ass_time(danmaku.time)
            duration = duration_marquee if danmaku.mode == 1 else duration_still
            end_time = self._seconds_to_ass_time(danmaku.time + duration)

            effect_parts = [f"{{\\c{self._decimal_to_ass_color(danmaku.color)}}}"]
            if transparency > 0:
                effect_parts.append(f"{{\\alpha&H{transparency:02X}&}}")

            if danmaku.mode == 5:
                style_name = "DanmakuTop"
                track_index = self._find_track(top_track_occupied, danmaku.time, duration, index)
                y_pos = top_y_start + track_index * top_track_height + (top_track_height // 2)
                effect_parts.append(f"{{\\an8\\pos(960,{y_pos})}}")
            elif danmaku.mode == 4:
                style_name = "DanmakuBottom"
                track_index = self._find_track(bottom_track_occupied, danmaku.time, duration, index)
                y_pos = bottom_y_start + track_index * bottom_track_height + (bottom_track_height // 2)
                effect_parts.append(f"{{\\an2\\pos(960,{y_pos})}}")
            else:
                style_name = "DanmakuScroll"
                text_width = len(danmaku.text.encode("utf-8", "ignore")) * font_size * 0.6
                track_index = self._find_track(track_occupied, danmaku.time, duration, index)
                y_pos = y_start + track_index * track_height + (track_height // 2)
                effect_parts.append(f"{{\\move(1920,{y_pos},{-int(text_width)},{y_pos})}}")

            ass_lines.append(
                f"Dialogue: 0,{start_time},{end_time},{style_name},,0,0,0,,{''.join(effect_parts)}{text}\n"
            )

        return "".join(ass_lines)

    @staticmethod
    def _find_track(occupied: List[float], start_time: float, duration: float, fallback_seed: int) -> int:
        for index, until in enumerate(occupied):
            if start_time >= until:
                occupied[index] = start_time + duration
                return index
        fallback = fallback_seed % len(occupied)
        occupied[fallback] = start_time + duration
        return fallback

    @staticmethod
    def _escape_ass_text(text: str) -> str:
        text = text.replace("\\", "\\\\")
        text = text.replace("\r\n", "\\N").replace("\n", "\\N")
        text = text.replace("{", "｛").replace("}", "｝")
        return text

    @staticmethod
    def _seconds_to_ass_time(seconds: float) -> str:
        total_seconds = int(seconds)
        centiseconds = int(round((seconds - total_seconds) * 100))
        if centiseconds >= 100:
            total_seconds += 1
            centiseconds = 0
        hours = total_seconds // 3600
        minutes = (total_seconds % 3600) // 60
        secs = total_seconds % 60
        return f"{hours}:{minutes:02d}:{secs:02d}.{centiseconds:02d}"

    @staticmethod
    def _decimal_to_ass_color(decimal_color: int) -> str:
        red = (decimal_color >> 16) & 0xFF
        green = (decimal_color >> 8) & 0xFF
        blue = decimal_color & 0xFF
        return f"&H{blue:02X}{green:02X}{red:02X}&"

    def _persist_ass_if_needed(self, ass_content: str) -> None:
        save_config = self.settings.ass_save_defaults
        if not save_config["enabled"]:
            return
        save_path = str(save_config["save_path"]).strip()
        if not save_path:
            return
        try:
            output_dir = Path(save_path)
            output_dir.mkdir(parents=True, exist_ok=True)
            filename = datetime.now().strftime("danmaku_%Y%m%d_%H%M%S.ass")
            output_file = output_dir / filename
            output_file.write_text(ass_content, encoding="utf-8")
        except OSError as exc:
            logger.warning("保存ASS失败: %s", exc)

    @staticmethod
    def _empty_ass(params: Dict[str, object]) -> str:
        font = str(params.get("font", "微软雅黑"))
        font_size = _clamp_float(params.get("font_size", 25), 25.0, 8.0, 120.0)
        return f"""[Script Info]
; Empty ASS file generated by Bilibili Danmaku Proxy
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,{font},{font_size},&H00FFFFFF,&H000000FF,&H00000000,&H32000000,0,0,0,0,100,100,0,0,1,1.2,0.6,2,10,10,10,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
Dialogue: 0,0:00:00.00,0:00:05.00,Default,,0,0,0,,{{\\fs{font_size}}}弹幕加载中...
"""

    def _json_subtitle_to_srt(self, payload: str) -> str:
        try:
            data = json.loads(payload)
        except json.JSONDecodeError:
            return payload

        body = data.get("body")
        if not isinstance(body, list):
            return payload

        blocks: List[str] = []
        for index, item in enumerate(body, start=1):
            if not isinstance(item, dict):
                continue
            start = self._seconds_to_srt_time(float(item.get("from", 0.0)))
            end = self._seconds_to_srt_time(float(item.get("to", 0.0)))
            content = html.unescape(str(item.get("content", ""))).strip()
            if not content:
                continue
            blocks.append(f"{index}\n{start} --> {end}\n{content}\n")
        return "\n".join(blocks)

    @staticmethod
    def _seconds_to_srt_time(seconds: float) -> str:
        total_seconds = int(seconds)
        milliseconds = int(round((seconds - total_seconds) * 1000))
        if milliseconds >= 1000:
            total_seconds += 1
            milliseconds = 0
        hours = total_seconds // 3600
        minutes = (total_seconds % 3600) // 60
        secs = total_seconds % 60
        return f"{hours:02d}:{minutes:02d}:{secs:02d},{milliseconds:03d}"


converter = DanmakuToASSConverter(settings)


def _build_request_params() -> Dict[str, object]:
    defaults = settings.danmaku_defaults
    return {
        "font": request.args.get("font", defaults["font"]),
        "font_size": request.args.get("font_size", defaults["font_size"]),
        "alpha": request.args.get("alpha", defaults["alpha"]),
        "display_area": request.args.get("display_area", defaults["display_area"]),
        "duration_marquee": request.args.get(
            "duration_marquee", defaults["duration_marquee"]
        ),
        "duration_still": request.args.get("duration_still", defaults["duration_still"]),
    }


@app.route("/subtitle", methods=["GET"])
def subtitle() -> Response:
    subtitle_url = (request.args.get("url") or "").strip()
    if subtitle_url:
        logger.info("=" * 50)
        logger.info("Fetching subtitle: %s", subtitle_url)
        subtitle_content = converter.fetch_remote_subtitle(subtitle_url)
        status_code = 200 if subtitle_content else 502
        return Response(
            subtitle_content or "",
            mimetype="text/plain; charset=utf-8",
            status=status_code,
            headers={"Access-Control-Allow-Origin": "*", "Cache-Control": "no-store"},
        )

    cid = (request.args.get("cid") or "").strip()
    params = _build_request_params()
    if not cid:
        return Response(
            converter._empty_ass(params),
            mimetype="text/plain; charset=utf-8",
            headers={"Access-Control-Allow-Origin": "*"},
        )

    logger.info("=" * 50)
    logger.info("Processing danmaku for CID: %s", cid)
    ass_content = converter.get_ass_for_cid(cid, params)
    return Response(
        ass_content,
        mimetype="text/plain; charset=utf-8",
        headers={
            "Content-Type": "text/plain; charset=utf-8",
            "Access-Control-Allow-Origin": "*",
            "Cache-Control": "no-store",
            "X-Danmaku-Ass": "1",
        },
    )


@app.route("/test/<cid>", methods=["GET"])
def test_ass(cid: str) -> str:
    params = settings.danmaku_defaults
    ass_content = converter.get_ass_for_cid(cid, params)
    preview = "\n".join(ass_content.splitlines()[:40])
    return f"""
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="utf-8">
    <title>ASS 预览 - {cid}</title>
    <style>
        body {{ font-family: sans-serif; margin: 24px; }}
        pre {{ white-space: pre-wrap; background: #f5f5f5; padding: 16px; border-radius: 8px; }}
    </style>
</head>
<body>
    <h2>CID: {cid}</h2>
    <p><a href="/subtitle?cid={cid}" target="_blank">打开完整 ASS</a></p>
    <pre>{preview}</pre>
</body>
</html>
"""


@app.route("/reload", methods=["POST"])
def reload_config() -> Response:
    settings.reload()
    return jsonify(
        {
            "status": "ok",
            "host": settings.host,
            "port": settings.port,
            "danmaku_server": f"http://{settings.host}:{settings.port}",
        }
    )


@app.route("/health", methods=["GET"])
def health() -> Response:
    return jsonify(
        {
            "status": "healthy",
            "service": "Bilibili Danmaku to ASS Proxy",
            "time": datetime.now().isoformat(),
            "host": settings.host,
            "port": settings.port,
            "recommended_bilibili_config": {
                "danmaku.enable": True,
                "danmaku.server": f"http://{settings.host}:{settings.port}",
                "danmaku.useLocalProxy": True,
                "danmaku.localProxy": f"http://{settings.host}:{settings.port}",
            },
            "endpoints": {
                "/subtitle?cid=<cid>": "返回ASS字幕",
                "/test/<cid>": "ASS预览",
                "/reload": "重新加载配置",
                "/health": "健康检查",
            },
        }
    )


def maybe_launch_potplayer() -> None:
    if not settings.auto_launch_potplayer:
        logger.info("AutoLaunch=false，仅启动字幕代理服务")
        return

    potplayer_path = settings.potplayer_path
    if not os.path.exists(potplayer_path):
        logger.warning("PotPlayer 路径不存在: %s", potplayer_path)
        return

    try:
        logger.info("启动 PotPlayer: %s", potplayer_path)
        kwargs = {"shell": False}
        if os.name == "nt":
            kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW
        subprocess.Popen([potplayer_path], **kwargs)
    except Exception as exc:
        logger.warning("启动 PotPlayer 失败: %s", exc)


def main() -> None:
    logger.info("BilibiliPotPlayer 弹幕字幕代理启动")
    logger.info("监听地址: http://%s:%s", settings.host, settings.port)
    logger.info("建议在 Bilibili_Config.json 中配置 danmaku.server=%s", f"http://{settings.host}:{settings.port}")

    maybe_launch_potplayer()

    app.run(
        host=settings.host,
        port=settings.port,
        debug=settings.debug,
        threaded=True,
        use_reloader=False,
    )


if __name__ == "__main__":
    main()
