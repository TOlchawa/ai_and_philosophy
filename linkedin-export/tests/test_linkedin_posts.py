"""Run: python -m unittest discover linkedin-export/tests"""
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import linkedin_posts as lp  # noqa: E402

FIX = HERE / "fixtures"


class CleanText(unittest.TestCase):
    def test_hashtags_and_mentions(self):
        self.assertEqual(lp.clean_text(r"{hashtag|\#|AI} x"), "#AI x")
        self.assertEqual(lp.clean_text("hasztag#AI hashtag\n#ML"), "#AI #ML")
        self.assertEqual(lp.clean_text("@[Jan K](urn:li:person:1) hi"), "Jan K hi")

    def test_date_from_activity_id(self):
        d = lp.activity_date("urn:li:activity:7319359487372754945")
        self.assertEqual(d.strftime("%Y-%m-%d"), "2025-04-19")


class Convert(unittest.TestCase):
    def run_tool(self, *sources, extra=()):
        out = Path(tempfile.mkdtemp())
        rc = lp.main([*map(str, sources), "--out", str(out), "--compare-with",
                      str(HERE.parent.parent / "notes"), *extra])
        self.assertEqual(rc, 0)
        return out, json.loads((out / "posts.json").read_text(encoding="utf-8"))

    def test_shares_csv(self):
        out, posts = self.run_tool(FIX / "Shares.csv")
        self.assertEqual([p["file"] for p in posts], ["001.20260419.md", "002.20260502.md"])
        first = (out / "001.20260419.md").read_text(encoding="utf-8")
        self.assertTrue(first.startswith("**A quick retrospective**\n\nI remember"))
        self.assertIn("#AI #Robotics", first)
        self.assertEqual(posts[0]["on_blog"], "32.20260419.md")
        self.assertEqual(posts[1]["on_blog"], "")
        second = (out / "002.20260502.md").read_text(encoding="utf-8")
        self.assertIn('Jan Kowalski za rozmowę, "w cudzysłowie"', second)
        self.assertTrue(second.rstrip().endswith("https://example.com/artykul"))

    def test_zip_and_options(self):
        tmp = Path(tempfile.mkdtemp()) / "export.zip"
        with zipfile.ZipFile(tmp, "w") as z:
            z.write(FIX / "Shares.csv", "Shares.csv")
        out, posts = self.run_tool(tmp, extra=("--start-number", "33", "--include-reposts", "--link"))
        self.assertEqual(posts[0]["file"], "033.20260419.md")
        self.assertEqual(len(posts), 3)
        self.assertIn("[LinkedIn](https://www.linkedin.com/feed/update/",
                      (out / "033.20260419.md").read_text(encoding="utf-8"))

    def test_extension_json(self):
        out, posts = self.run_tool(FIX / "linkedin-posts.json")
        self.assertEqual(len(posts), 2)  # the repost and the quoted repost are left out
        self.assertEqual(posts[0]["on_blog"], "32.20260419.md")
        self.assertIn("#AI Rest of the text.", (out / posts[0]["file"]).read_text(encoding="utf-8"))

    def test_both_sources_are_merged(self):
        _, posts = self.run_tool(FIX / "Shares.csv", FIX / "linkedin-posts.json")
        self.assertEqual(len(posts), 3)  # the retrospective is in both


if __name__ == "__main__":
    unittest.main()
