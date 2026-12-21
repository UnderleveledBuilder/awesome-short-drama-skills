"""Offline checks for model guides, primary sources and published deep links."""
import re
import unittest

import learning
import references
import workshops
from guide_links import GuideLinks


# A reader following an existing link should still land on the relevant lesson.
SECTIONS = {
    "image-to-video": ("choose", "task", "inputs", "samples"),
    "grok-image-to-video": ("compare", "fix"),
    "hailuo-image-to-video": ("h3",),
    "kling-image-to-video": ("omni", "element"),
    "runway-image-to-video": ("angle",),
    "seedance-image-to-video": ("reference", "repair"),
    "veo-image-to-video": ("trim", "ingredients"),
    "wan-image-to-video": ("continue", "mode"),
}


def article(slug):
    return (learning.WEB / "content/zh" / f"guides__{slug}.html").read_text(encoding="utf-8")


class Workshops(unittest.TestCase):
    def test_models_are_distinct_and_actionable(self):
        lessons, routes = learning.contents()
        self.assertTrue(set(workshops.LESSONS) <= set(routes["video"]))
        self.assertEqual(set(workshops.LESSONS), set(SECTIONS))
        self.assertIn(workshops.CAST, routes["casting"])
        prompts = set()
        for slug in (*workshops.LESSONS, workshops.CAST):
            with self.subTest(slug=slug):
                for field in ("title", "description", "goal"):
                    self.assertTrue(lessons[slug][field].strip())
                self.assertFalse({"exercise", "check"} & lessons[slug].keys())
                raw = article(slug)
                for file in re.findall(r'(?:src|href|poster)="(/static/[^"]+)"', raw):
                    self.assertTrue((learning.WEB / file.lstrip("/")).is_file(), file)
                if slug == workshops.CAST:
                    continue
                for anchor in (*SECTIONS[slug], "shoot"):
                    self.assertEqual(raw.count(f'id="{anchor}"'), 1)
                    self.assertRegex(raw, f'<h2 id="{anchor}">[^<]+</h2>\\s*<(p|ul|!-- video-menu)')
                if slug != workshops.HUB:
                    self.assertEqual(raw.count('id="start"'), 1)
                    self.assertEqual(raw.count('id="prompt"'), 1)
                    self.assertLess(raw.index('id="prompt"'), raw.index("<pre data-render"))
                    self.assertLess(raw.index("<pre data-render"), raw.index('id="start"'))
                    prompt = re.search(r"<pre data-render[^>]*>(.+?)</pre>", raw, re.S)[1]
                    self.assertNotIn(prompt, prompts)
                    prompts.add(prompt)
                    self.assertIn('data-copy="excerpt-1"', learning.excerpts(raw, slug))
                    if slug == "grok-image-to-video":
                        self.assertEqual(prompt, "Generate a slow and serene time-lapse")
                    else:
                        self.assertRegex(prompt, "【[^】]+】")
        self.assertGreaterEqual(len(prompts), 7)
        self.assertEqual(len(prompts), len(workshops.MODELS))

    def test_cases_match_source_notes_without_vendor_links_or_local_takes(self):
        lessons, _ = learning.contents()
        for slug, subject in {
            "image-to-video": "办公室",
            "grok-image-to-video": "银河",
            "hailuo-image-to-video": "咖啡馆",
            "kling-image-to-video": "办公室",
            "runway-image-to-video": "扬尘",
            "seedance-image-to-video": "车窗",
            "veo-image-to-video": "熔岩灯",
            "wan-image-to-video": "木箱",
        }.items():
            with self.subTest(slug=slug):
                raw = article(slug)
                self.assertIn(subject, raw.split('id="shoot"', 1)[1].split("<h2", 1)[0])
                refs = lessons[slug]["references"]
                self.assertTrue(any(subject in row["supports"] for row in refs))
                page = raw + references.render(refs) + workshops.menu() + lessons[slug].get("example", "")
                self.assertNotRegex(page, r"drummer-|rehearsal|frame-kit|two-takes|雨夜|鼓手|正片第三镜")
                links = GuideLinks()
                links.feed(page)
                links.close()
                self.assertEqual(links.found, [])
                for url in re.findall(r'(?:href|src)="([^"]+)"', page):
                    self.assertTrue(url.startswith(("/guides/", "/watch/foyege/", "https://www.youtube.com/watch?")), url)

    def test_casting_and_original_footage_reachable_from_case(self):
        course = article("foyege-ai-film")
        for topic in ("casting", "models", "motion", "quality-check", "film", "rushes"):
            self.assertEqual(course.count(f'id="{topic}"'), 1)
        self.assertIn(learning.guide_url(workshops.CAST, "audition"), course)
        for raw in (course, article(workshops.HUB)):
            self.assertEqual(raw.count("<!-- video-menu -->"), 1)
            page = raw.replace("<!-- video-menu -->", workshops.menu())
            for key, *_ in workshops.MODELS:
                self.assertIn(learning.guide_url(f"{key}-image-to-video"), page)
        for slug in (workshops.HUB, "seedance-image-to-video"):
            raw = article(slug)
            self.assertNotRegex(raw, r"/watch/|youtube\.com|bilibili\.com")
            self.assertIn("全能参考", raw)
            self.assertIn("车窗", raw)
            refs = references.render(learning.contents()[0][slug]["references"])
            self.assertIn("NZog-5vbTTA&amp;t=228s", refs)
            self.assertIn("04:50", refs)
            self.assertIn("720P", refs)


if __name__ == "__main__":
    unittest.main()
