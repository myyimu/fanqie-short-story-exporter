"""Exercise the Android boundary without requiring an Android device."""

import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from fanqie_short_story.android import (
    android_background_share_url,
    prepare_android_background_export,
    prepare_android_export,
)
from fanqie_short_story.client import Story
from fanqie_short_story.link import ShareLink
from fanqie_short_story.web import ExportResult


SHORT_A = "https://changdunovel.com/t/example123/"
SHORT_B = "https://changdunovel.com/t/another456/"
SHARE_PAGE = (
    "https://changdunovel.com/ug/pages/short-story-share"
    "?post_id=123&post_type=13&aid=1967&update_version_code=123"
    "&share_code=sample&percent=30"
)


class AndroidExportTests(unittest.TestCase):
    def test_background_share_accepts_one_short_link_or_normalized_share_page(self):
        self.assertEqual(android_background_share_url(f"《示例》{SHORT_A}。"), SHORT_A)
        url = android_background_share_url(SHARE_PAGE + "&user_id=example&did=example&share_token=example")
        self.assertEqual(url, ShareLink.parse(SHARE_PAGE, use_shared_percent=True).referer)
        self.assertIn("percent=30", url)
        self.assertEqual(android_background_share_url(f"{SHORT_A}\n{SHORT_B}"), "")
        self.assertEqual(android_background_share_url("https://fanqienovel.com/page/123"), "")
        self.assertEqual(android_background_share_url("https://changdunovel.com/ug/pages/book-share?book_id=123"), "")

    def test_background_export_keeps_original_share_percentage(self):
        story = Story("示例", "", "123", "456", "<p>分享预览</p>", "分享预览")
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "export.tmp"
            with patch("fanqie_short_story.android.fetch_story", return_value=story) as fetch:
                response = prepare_android_background_export(SHARE_PAGE, str(path))
            self.assertEqual(response, ("ok", "示例-123.txt"))
            self.assertIn("分享预览", path.read_text(encoding="utf-8"))
            self.assertEqual(fetch.call_args.args[0].percent, 30)

    def test_copied_single_story_creates_file(self):
        text = f"推荐一章短篇《示例》{SHORT_A}\u00a0  “"
        result = ExportResult("example.txt", "text/plain", b"story", "示例", "", 5, 0)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "export.tmp"
            with patch("fanqie_short_story.android.prepare_export", return_value=result) as export:
                response = prepare_android_export(text, "txt", "skip", str(path))
            self.assertEqual(response, ("ok", "example.txt", "text/plain", 5, 0, "示例", ""))
            self.assertEqual(path.read_bytes(), b"story")
            export.assert_called_once_with(SHORT_A, ["txt"], "skip")

    def test_multiple_stories_use_batch_and_keep_limit(self):
        text = f"第一篇：{SHORT_A}。\n第二篇：{SHORT_B}！"
        result = ExportResult("stories.zip", "application/zip", b"zip", "合集", "", 8, 0)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "export.tmp"
            with patch("fanqie_short_story.android.prepare_batch_export", return_value=result) as export:
                response = prepare_android_export(text, "txt,epub", "remote", str(path))
            self.assertEqual(response[:3], ("ok", "stories.zip", "application/zip"))
            export.assert_called_once_with([SHORT_A, SHORT_B], ["txt", "epub"], "remote")

    def test_missing_link_does_not_create_file(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "export.tmp"
            response = prepare_android_export("只有标题，没有链接", "txt", "skip", str(path))
            self.assertEqual(response[0], "error")
            self.assertFalse(path.exists())


if __name__ == "__main__":
    unittest.main()
