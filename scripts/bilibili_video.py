"""Read a public Bilibili video's author-supplied description and publication time."""
import argparse
import json
import re
from datetime import datetime
from urllib.parse import urlencode
from urllib.request import ProxyHandler, Request, build_opener

from cn_research import CHINA_TIME, original_link


def video_info(url):
    link = original_link(url)
    if not link or link[0] != "bilibili" or "/video/" not in link[1]:
        raise ValueError("请输入 B 站 BV 或 av 视频的详情链接")
    code = link[1].rsplit("/", 1)[1]
    key, value = ("bvid", code) if code.startswith("BV") else ("aid", code[2:])
    endpoint = "https://api.bilibili.com/x/web-interface/view?" + urlencode({key: value})
    request = Request(endpoint, headers={"User-Agent": "Mozilla/5.0", "Referer": "https://www.bilibili.com/"})
    with build_opener(ProxyHandler({})).open(request, timeout=12) as response:
        payload = json.load(response)
    if payload.get("code") != 0 or not isinstance(payload.get("data"), dict):
        raise ValueError("B 站未返回可公开读取的视频详情")
    row = payload["data"]
    if not re.fullmatch(r"BV[A-Za-z0-9]{10}", row.get("bvid", "")) or not row.get("pubdate"):
        raise ValueError("B 站返回的版本或发布日期不完整")
    return {"url": "https://www.bilibili.com/video/" + row["bvid"], "title": row.get("title"),
            "date": datetime.fromtimestamp(row["pubdate"], CHINA_TIME).date().isoformat(),
            "author": row.get("owner", {}).get("name"), "description": row.get("desc", "")}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url")
    args = parser.parse_args()
    try:
        print(json.dumps(video_info(args.url), ensure_ascii=False, indent=2))
    except (ValueError, OSError, KeyError) as exc:
        parser.exit(2, f"{exc}\n")


if __name__ == "__main__":
    main()
