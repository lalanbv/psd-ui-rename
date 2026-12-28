"""<summary>離線驗證正式版選擇、失敗重試與重複發佈保護。</summary>"""
import hashlib
import unittest
from unittest.mock import patch

import release

LAST = dict(id=1, tag_name="v1.0.3", published_at="2026-12-28T09:04:51Z",
            draft=False, prerelease=False, target_commitish="old")
DRAFT = dict(id=2, tag_name="v1.0.4", draft=True, body=release.MARKER,
             author={"login": "github-actions[bot]"}, assets=[])
DATA = b"test"
ASSET = dict(id=3, name=release.PACKAGE.name, state="uploaded", size=len(DATA),
             digest="sha256:" + hashlib.sha256(DATA).hexdigest())


class ReleaseTests(unittest.TestCase):
    """<summary>以模擬的 GitHub 回應驗證各階段的寫入時機。</summary>"""

    def test_versions(self):
        """<summary>依發佈時間選擇正式版，忽略草稿和預覽版。</summary>"""
        self.assertEqual(release.next_version([], "new"), "v1.0.0")
        preview = dict(LAST, published_at="2027-01-02", tag_name="v2.0.0-rc", prerelease=True)
        self.assertEqual(release.next_version([DRAFT, preview, LAST], "new"), "v1.0.4")
        later = dict(LAST, published_at="2027-01-01", tag_name="v2.5.99")
        self.assertEqual(release.next_version([later, LAST], "new"), "v2.5.100")
        with self.assertRaises(ValueError):
            release.next_version([dict(LAST, tag_name="unknown")], "new")

    @patch("release.request")
    def test_retry(self, api):
        """<summary>附件損壞時只留草稿，下一次推送可用同一版號發佈新提交。</summary>"""
        api.side_effect = [[LAST], [], DRAFT, dict(ASSET, digest="bad")]
        with self.assertRaises(ValueError):
            release.publish("broken", "first", DATA)
        self.assertEqual(api.call_args_list[2].args[2]["tag_name"], "v1.0.4")
        self.assertTrue(api.call_args_list[2].args[2]["draft"])
        stale = dict(DRAFT, assets=[ASSET])
        done = dict(LAST, tag_name="v1.0.4", html_url="ok", target_commitish="fixed")
        api.reset_mock()
        api.side_effect = [[stale, LAST], [], stale, None, ASSET, done]
        release.publish("fixed", "next", DATA)
        self.assertEqual(api.call_args_list[2].args[2]["target_commitish"], "fixed")
        self.assertEqual(api.call_args_list[3].args, ("DELETE", "releases/assets/3"))
        self.assertFalse(api.call_args.args[2]["draft"])
        api.reset_mock()
        api.side_effect = [[done, LAST]]
        release.publish("fixed", "next", DATA)
        api.assert_called_once()

    @patch("release.request")
    def test_conflicts(self, api):
        """<summary>人工草稿和既有標籤衝突時停止，禁止覆寫或跳號。</summary>"""
        api.side_effect = [[LAST, dict(DRAFT, body="manual")], []]
        with self.assertRaises(ValueError):
            release.publish("new", "notes", DATA)
        api.side_effect = [[LAST], [{"ref": "refs/tags/v1.0.4", "object": {"sha": "other"}}]]
        with self.assertRaises(ValueError):
            release.publish("new", "notes", DATA)

    @patch("release.request")
    def test_failed_query(self, api):
        """<summary>查詢中斷不可回退到初始版。</summary>"""
        api.side_effect = OSError("offline")
        with self.assertRaises(OSError):
            release.publish("new", "notes", DATA)
        api.assert_called_once()


if __name__ == "__main__":
    unittest.main()
