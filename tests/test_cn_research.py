import io
import json
import sys
import unittest
from datetime import date
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import bilibili_video
import booklists
import cn_research as cn


class SourcesTests(unittest.TestCase):
    def test_detail_links_only_and_no_tracking(self):
        urls = {
            "xiaohongshu": "https://www.xiaohongshu.com/explore/0123456789abcdef01234567",
            "bilibili": "https://www.bilibili.com/video/BV11a411v7mA",
            "weixin": "https://mp.weixin.qq.com/s/test-id",
            "douyin": "https://www.douyin.com/video/123456789",
            "zhihu": "https://www.zhihu.com/question/1/answer/2",
        }
        for site, url in urls.items():
            self.assertEqual(cn.original_link(url + "?xsec_token=private#position"), (site, url))
        for url in ("https://www.zhihu.com/search?q=hello", "https://mp.weixin.qq.com@evil.example/s/abc",
                    "https://www.xiaohongshu.com/user/profile/abcdefgh", "https://weixin.sogou.com/link?url=tmp",
                    "https://www.douyin.com.evil.example/video/123", "https://mp.weixin.qq.com/s?mid=2",
                    "https://www.bilibili.com/list/123?bvid=BV11a411v7mA", "https://[broken", None):
            self.assertIsNone(cn.original_link(url))

    def test_index_extracts_text_filters_site_and_deduplicates(self):
        link = "https://zhuanlan.zhihu.com/p/23456"
        card = f'<h3 class="res-title "><a href="/redirect" data-mdurl="{link}"><b>短篇</b>小说</a></h3>'
        wrong_site = card.replace(link, "https://www.douyin.com/video/42")
        with patch.object(cn, "public_html", return_value=("ok", card * 2 + wrong_site)):
            status, rows = cn.index_search("zhihu", "短篇", 5)
        self.assertEqual(status, "candidates")
        self.assertEqual(rows, [{"title": "短篇小说", "url": link}])

    def test_temporary_links_never_qualify_as_evidence(self):
        temp = '<h3><a href="/link?url=temporary">文章</a></h3>'
        with patch.object(cn, "public_html", return_value=("ok", temp)):
            result = cn.research("书", ["weixin"], "index", 2)["sources"][0]
        self.assertEqual(result["status"], "temporary_links")
        link = result["candidates"][0]["discovery_url"]
        entry = {"voice": "读者", "point": "一项具体观点", "date": "2026-11-19", "url": link}
        with self.assertRaises(ValueError):
            booklists.checked_evidence([entry], date(2026, 11, 25))
        entry.update(url="https://mp.weixin.qq.com/s/article", point=" ")
        with self.assertRaises(ValueError):
            booklists.checked_evidence([entry], date(2026, 11, 25))

    def test_unavailable_site_is_visible_and_other_sites_survive(self):
        with patch.object(cn, "index_search", return_value=("http_403", [])), \
             patch.object(cn, "search_page", return_value=("verification_required", [])):
            report = cn.research("短篇", list(cn.SITES), "index", 1)
        self.assertEqual(len(report["sources"]), 5)
        weixin = report["sources"][1]
        self.assertEqual(weixin["attempts"], {"sogou_weixin": "verification_required", "360": "http_403"})
        self.assertEqual((date.fromisoformat(report["end"]) - date.fromisoformat(report["start"])).days, 29)

    def test_opencli_read_only_search_and_no_guessed_dates(self):
        row = {"url": "https://www.douyin.com/video/456", "desc": "作品文案", "author": "读者"}
        success = SimpleNamespace(stdout=json.dumps({"ok": True, "data": [row]}), returncode=0)
        with patch.object(cn, "opencli_command", return_value=["opencli"]), \
             patch.object(cn.subprocess, "run", return_value=success) as run:
            status, data = cn.opencli_search("douyin", "书 & 短评", 5)
        self.assertEqual(run.call_args.args[0], ["opencli", "douyin", "search", "书 & 短评", "--limit", "5", "-f", "json"])
        self.assertEqual(status, "candidates")
        self.assertNotIn("date", data[0])
        self.assertEqual(data[0]["author_hint"], "读者")

    def test_bilibili_uses_date_of_original_and_normalizes_older_av_links(self):
        payload = {"code": 0, "data": {"bvid": "BV11a411v7mA", "title": "读书",
                   "pubdate": 1650708575, "desc": "简介", "owner": {"name": "作者"}}}
        opener = Mock()
        opener.open.return_value = io.BytesIO(json.dumps(payload).encode())
        with patch.object(bilibili_video, "build_opener", return_value=opener):
            row = bilibili_video.video_info("https://www.bilibili.com/video/av213376772")
        self.assertEqual(row["date"], "2022-04-23")
        self.assertTrue(row["url"].endswith("/BV11a411v7mA"))
        self.assertTrue(opener.open.call_args.args[0].full_url.endswith("aid=213376772"))

    def test_public_book_search_filters_soldout_and_only_receives_title(self):
        book = {"bookId": "1", "title": "羊脂球", "author": "莫泊桑", "readerLink": "https://weread.qq.com/web/reader/abc"}
        payload = {"books": [{"bookInfo": book}, {"bookInfo": dict(book, soldout=1)}]}
        opener = Mock()
        opener.open.return_value = io.BytesIO(json.dumps(payload).encode())
        with patch.object(booklists, "build_opener", return_value=opener), \
             patch.object(booklists, "api", side_effect=AssertionError):
            rows = booklists.search("羊脂球")
        self.assertEqual([r["bookId"] for r in rows], ["1"])
        request = opener.open.call_args.args[0]
        self.assertIsNone(request.get_header("Authorization"))
        self.assertEqual(request.full_url, "https://weread.qq.com/web/search/global?"
                         "keyword=%E7%BE%8A%E8%84%82%E7%90%83")


if __name__ == "__main__":
    unittest.main()
