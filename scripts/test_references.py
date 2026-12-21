import unittest

import learning
import references
from guide_links import GuideLinks


class SourceTests(unittest.TestCase):
    def test_all_guides_have_traceable_sources(self):
        catalog = references.catalog(learning.WEB)
        guides, _ = learning.contents()
        self.assertTrue(set(catalog) <= set(guides))
        for slug, guide in guides.items():
            with self.subTest(slug=slug):
                refs = guide["references"]
                self.assertTrue(refs)
                html = references.render(refs)
                self.assertEqual(html.count("<cite"), len(refs))
                links = GuideLinks()
                links.feed(html)
                self.assertEqual(links.found, [])
                for item in refs:
                    self.assertIn(" · ", item["source"])
                    self.assertTrue(item["supports"].strip())
        film = references.render(guides["foyege-ai-film"]["references"])
        self.assertIn("NZog-5vbTTA", film)
        self.assertRegex(film, r"\d\d:\d\d")
        for slug, guide in guides.items():
            if slug.startswith("seedance-"):
                self.assertRegex(references.render(guide["references"]), "火山|即梦|字节")

    def test_daily_article_without_a_catalog_record(self):
        text = "reference: 作者 · 镜头 1 | 左侧的光源。\nreference: 片方 · 镜头 2 | 摇镜。"
        self.assertEqual(len(references.collect({}, "post", text)), 2)
        for bad in ("", "reference: 来源不详", "reference: 出版社 · 画册 | ",
                    "reference: https://example.com · 画册 | 示意图", text + "\n" + text):
            with self.assertRaises(ValueError):
                references.collect({}, "post", bad)

    def test_unapproved_external_links_do_not_reach_readers(self):
        for url in ("//evil.invalid", "/guides/../exit", "https://example.com",
                    "https://www.youtube.com@evil.invalid", "https://www.volcengine.com/docs/",
                    "https://jimeng.jianying.com/", "https://runwayml.com/"):
            with self.assertRaises(ValueError):
                references.collect({"x": [{"source": "A · B", "supports": "C", "url": url}]}, "x", "")
