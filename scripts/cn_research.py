"""Find public reading discussions on Chinese platforms. Python 3.9+, stdlib only."""
import argparse
import json
import os
import re
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, quote, urlencode, urljoin, urlsplit
from urllib.request import ProxyHandler, Request, build_opener


SITES = {
    "xiaohongshu": ("小红书", "xiaohongshu.com", "https://www.xiaohongshu.com/search_result?keyword={}"),
    "weixin": ("微信公众号", "mp.weixin.qq.com", "https://weixin.sogou.com/weixin?type=2&query={}"),
    "douyin": ("抖音", "douyin.com", "https://www.douyin.com/search/{}"),
    "zhihu": ("知乎", "zhihu.com", "https://www.zhihu.com/search?type=content&q={}"),
    "bilibili": ("B站", "bilibili.com", "https://search.bilibili.com/all?keyword={}"),
}
CHINA_TIME = timezone(timedelta(hours=8))


def original_link(value):
    """Return platform and a public permalink, excluding profiles, search and credentials."""
    if not isinstance(value, str):
        return None
    try:
        parts = urlsplit(value)
    except ValueError:
        return None
    if parts.scheme not in ("https", "http") or not parts.netloc:
        return None
    host, path = parts.netloc.lower(), parts.path.rstrip("/")
    if host == "mp.weixin.qq.com":
        if re.fullmatch(r"/s/[A-Za-z0-9_-]+", path):
            return "weixin", "https://" + host + path
        if path == "/s":
            params = parse_qs(parts.query)
            ids = {}
            for key, pattern in (("__biz", r"[A-Za-z0-9+/=_-]+"), ("mid", r"\d+"),
                                 ("idx", r"\d+"), ("sn", r"[A-Fa-f0-9]+")):
                values = params.get(key, [])
                if len(values) != 1 or not re.fullmatch(pattern, values[0]):
                    return None
                ids[key] = values[0]
            return "weixin", "https://" + host + path + "?" + urlencode(ids)
    if host in ("www.xiaohongshu.com", "xiaohongshu.com"):
        note = re.fullmatch(r"/(?:explore|discovery/item|search_result)/([a-fA-F0-9]{24})", path)
        if note:
            return "xiaohongshu", "https://www.xiaohongshu.com/explore/" + note[1]
    if host in ("www.douyin.com", "douyin.com", "jingxuan.douyin.com"):
        video = re.fullmatch(r"/(?:m/)?(video|note)/(\d+)", path)
        if video:
            return "douyin", "https://www.douyin.com/" + video[1] + "/" + video[2]
    if host in ("bilibili.com", "www.bilibili.com", "m.bilibili.com"):
        if re.fullmatch(r"/(?:video/(?:BV[0-9A-Za-z]{10}|av\d+)|read/cv\d+|opus/\d+)", path):
            return "bilibili", "https://www.bilibili.com" + path
    if host in ("www.zhihu.com", "zhihu.com") and re.fullmatch(r"/question/\d+(?:/answer/\d+)?|/answer/\d+", path):
        return "zhihu", "https://www.zhihu.com" + path
    if host == "zhuanlan.zhihu.com" and re.fullmatch(r"/p/\d+", path):
        return "zhihu", "https://" + host + path
    return None


class ResultCards(HTMLParser):
    """Read public 360 result headings, including markup inside the anchor."""
    def __init__(self, weixin=False):
        super().__init__(convert_charrefs=True)
        self.weixin = weixin
        self.heading = False
        self.anchor = None
        self.rows = []
        self.title = []
        self.in_title = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "title":
            self.in_title = True
        if tag == "h3":
            self.heading = self.weixin or "res-title" in (attrs.get("class") or "").split()
        if self.heading and tag == "a":
            self.anchor = [attrs.get("data-mdurl") or attrs.get("href") or "", []]

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False
        if tag == "a" and self.anchor is not None:
            url, chunks = self.anchor
            self.rows.append({"url": url, "title": "".join(chunks).strip()})
            self.anchor = None
        if tag == "h3":
            self.heading = False

    def handle_data(self, data):
        if self.anchor is not None:
            self.anchor[1].append(data)
        if self.in_title:
            self.title.append(data)


def candidates(rows, site, limit):
    result, seen = [], set()
    for row in rows:
        if not isinstance(row, dict):
            continue
        match = original_link(row.get("url"))
        if not match or match[0] != site or match[1] in seen:
            continue
        seen.add(match[1])
        item = {"title": str(row.get("title") or row.get("desc") or "")[:220], "url": match[1]}
        if row.get("author"):
            item["author_hint"] = str(row["author"])[:90]
        result.append(item)
        if len(result) == limit:
            break
    return ("candidates" if result else "no_detail_links"), result


def public_html(url):
    request = Request(url, headers={"User-Agent": "Mozilla/5.0", "Accept-Language": "zh-CN"})
    try:
        with build_opener(ProxyHandler({})).open(request, timeout=12) as response:
            body = response.read(2_000_000).decode(response.headers.get_content_charset() or "utf-8", "replace")
    except HTTPError as exc:
        return f"http_{exc.code}", ""
    except (URLError, TimeoutError, OSError):
        return "network_error", ""
    return "ok", body


def search_page(url, site, limit, weixin=False):
    status, body = public_html(url)
    if status != "ok":
        return status, []
    cards = ResultCards(weixin=weixin)
    cards.feed(body)
    if cards.rows:
        if weixin:
            for row in cards.rows:
                row["url"] = urljoin(url, row["url"])
            return weixin_candidates(cards.rows, limit)
        return candidates(cards.rows, site, limit)
    if re.search("验证|访问异常|安全检查|captcha", "".join(cards.title), re.I):
        return "verification_required", []
    if re.search("没有找到|未找到相关|找不到和您|没有搜索到", body):
        return "no_results", []
    return "unrecognized_page", []


def index_search(site, query, limit):
    url = "https://www.so.com/s?" + urlencode({"q": f"site:{SITES[site][1]} {query}"})
    return search_page(url, site, limit)


def weixin_candidates(rows, limit):
    # Temporary Sogou links are discovery leads only, and never qualify as references.
    hits = []
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get("url"), str):
            continue
        if re.match(r"^https://weixin\.sogou\.com/link\?", row["url"]):
            hits.append({"title": str(row.get("title") or "")[:220], "discovery_url": row["url"]})
    status, direct = candidates(rows, "weixin", limit)
    if hits:
        return ("candidates" if direct else "temporary_links"), (direct + hits)[:limit]
    return status, direct


def opencli_command():
    exe = shutil.which("opencli")
    if exe and os.name == "nt" and Path(exe).suffix.lower() in (".cmd", ".bat", ".ps1"):
        # Invoke the npm entry point directly so a search term never becomes shell syntax.
        entry = Path(exe).parent / "node_modules/@jackwener/opencli/dist/src/main.js"
        node = shutil.which("node")
        return [node, str(entry)] if node and entry.is_file() else None
    return [exe] if exe else None


def opencli_search(site, query, limit):
    command = opencli_command()
    if not command:
        return "opencli_unavailable", []
    try:
        run = subprocess.run([*command, site, "search", query, "--limit", str(limit), "-f", "json"],
                             capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
    except subprocess.TimeoutExpired:
        return "timeout", []
    except OSError:
        return "opencli_unavailable", []
    if run.returncode:
        return "opencli_error", []
    try:
        data = json.loads(run.stdout)
    except ValueError:
        return "unrecognized_output", []
    if isinstance(data, dict):
        if data.get("ok") is False:
            return "opencli_error", []
        data = next((data[k] for k in ("data", "results", "rows", "items") if isinstance(data.get(k), list)), None)
    if not isinstance(data, list):
        return "unrecognized_output", []
    if not data:
        return "no_results", []
    if site == "weixin":
        return weixin_candidates(data, limit)
    return candidates(data, site, limit)


def research(query, sites, backend, limit):
    end = datetime.now(CHINA_TIME).date()
    start = end - timedelta(days=29)
    search = index_search if backend == "index" else opencli_search

    def collect(site):
        name, domain, native = SITES[site]
        page = native.format(quote(query, safe=""))
        attempts = {}
        if site == "weixin" and backend == "index":
            status, rows = search_page(page, site, limit, weixin=True)
            attempts["sogou_weixin"] = status
        else:
            rows = []
        if not rows:
            status, rows = search(site, query, limit)
            attempts["360" if backend == "index" else "opencli"] = status
        return {"site": site, "name": name, "status": status, "attempts": attempts, "candidates": rows,
                "web_query": f"site:{domain} {query} after:{start - timedelta(days=1)} before:{end + timedelta(days=1)}",
                "search_page": page}

    # Concurrent public queries; browser-backed commands share tabs and run sequentially.
    with ThreadPoolExecutor(max_workers=3 if backend == "index" else 1) as pool:
        coverage = list(pool.map(collect, sites))
    return {"start": start.isoformat(), "end": end.isoformat(), "backend": backend, "sources": coverage}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("query", help="公开检索词，不含私人笔记")
    parser.add_argument("--site", choices=SITES, action="append", help="可多次指定；默认五站")
    parser.add_argument("--backend", choices=("index", "opencli"), default="index")
    parser.add_argument("--limit", type=int, default=5, choices=range(1, 21), metavar="1..20")
    args = parser.parse_args()
    query = args.query.strip()
    if not query or query.startswith("-") or len(query) > 200 or any(ord(c) < 32 for c in query):
        parser.error("请输入 1–200 个字符的公开检索词")
    report = research(query, list(dict.fromkeys(args.site or SITES)), args.backend, args.limit)
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
