"""Tests for editorial coverage that don't need a browser or a generation account."""
import re
import unittest

import learning
import workshops


class Workshops(unittest.TestCase):
    def test_models_are_distinct_and_actionable(self):
        lessons, routes = learning.contents()
        self.assertTrue(set(workshops.LESSONS) <= set(routes["video"]))
        self.assertIn(workshops.CAST, routes["casting"])
        prompts = set()
        for slug in (*workshops.LESSONS, workshops.CAST):
            with self.subTest(slug=slug):
                for field in ("title", "description", "goal", "example"):
                    self.assertTrue(lessons[slug][field].strip())
                self.assertFalse({"exercise", "check"} & lessons[slug].keys())
                raw = (learning.WEB / "content/zh" / f"guides__{slug}.html").read_text()
                if slug not in (workshops.HUB, workshops.CAST):
                    self.assertIn('id="start"', raw)
                    self.assertIn('id="prompt"', raw)
                    self.assertLess(raw.index('id="prompt"'), raw.index("<pre data-render"))
                    self.assertLess(raw.index("<pre data-render"), raw.index('id="start"'))
                    self.assertIn('id="shoot"', raw)
                    shooting = raw.split('id="shoot"')[1]
                    self.assertIn('href="/static/rehearsal-3.png"', shooting)
                    self.assertIn('href="/guides/foyege-ai-film/#rushes"', shooting)
                    self.assertIn('<pre data-render', shooting)
                    self.assertIn("<!-- frame-kit -->", raw)
                    prompt = re.search(r"<pre data-render[^>]*>(.+?)</pre>", raw, re.S)[1]
                    self.assertNotIn(prompt, prompts)
                    prompts.add(prompt)
                for file in re.findall(r'(?:src|href|poster)="(/static/[^"]+)"', workshops.render(raw)):
                    self.assertTrue((learning.WEB / file.lstrip("/")).is_file(), file)
        self.assertGreaterEqual(len(prompts), 7)
        self.assertEqual(len(prompts), len(workshops.MODELS))

    def test_casting_and_sample_footage_reachable_from_case(self):
        source = learning.WEB / "content/zh/guides__foyege-ai-film.html"
        course = workshops.render(source.read_text())
        for topic in ("casting", "models", "motion", "quality-check"):
            self.assertEqual(course.count(f'id="{topic}"'), 1)
        self.assertIn(learning.guide_url(workshops.CAST, "audition"), course)
        for key, *_ in workshops.MODELS:
            self.assertIn(learning.guide_url(f"{key}-image-to-video"), course)
        self.assertEqual(course.count("<video "), 3)
        self.assertEqual(workshops.takes().count("<video "), 2)
        self.assertIn('id="film"', course)
        self.assertIn('id="rushes"', course)
        self.assertIn('src="/static/rehearsal.mp4"', course)
        self.assertEqual(course.count('<track kind="subtitles"'), 5)
        for i in range(1, 6):
            for ext in ("txt", "png", "mp4"):
                file = f"/static/rehearsal-{i}.{ext}"
                self.assertIn(f'href="{file}" download', course)
                self.assertTrue((learning.WEB / file[1:]).is_file())
        for video in ("drummer-pair.mp4", "drummer-start.mp4"):
            file = learning.WEB / "static" / video
            self.assertEqual(file.read_bytes()[4:8], b"ftyp")
            self.assertIn('href="/static/' + video + '" download', course)


if __name__ == "__main__":
    unittest.main()
