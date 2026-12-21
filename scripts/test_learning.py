"""In-memory regression tests for the learning catalogue and video-model entry points."""
from html import unescape
import re
import unittest

import build_site as site
import learning


class LearningTests(unittest.TestCase):
    def test_index_uses_the_lesson_in_the_readers_language(self):
        def lesson(headings):
            return {"body": '<div class="prose">' + headings + '</div><section id="practice"><h2>Other</h2>'}

        rows = '<li data-guide="sample" data-route="tools"><li data-guide="new">'
        sources = {
            "/guides/sample/": {"zh": lesson('<h2 id="one">导演</h2>'),
                                "en": lesson('<h2 id="one">Director</h2><h3>Her &amp; his &quot;cuts&quot;</h3>')},
            "/guides/new/": {"zh": lesson('<h2>表演</h2>')},
        }
        en = learning.index_headings(rows, sources, "en", lambda t: {"表演": "Acting"}.get(t, t))
        self.assertIn('data-sections="Director Her &amp; his &quot;cuts&quot;"', en)
        self.assertIn('data-sections="Acting"', en)
        self.assertNotIn("Other", en)
        de = learning.index_headings(rows, sources, "de", {"导演": "Regie", "表演": "Schauspiel"}.get)
        self.assertIn('data-sections="Regie"', de)
        self.assertIn('data-sections="Schauspiel"', de)

    def test_unsupported_model_keeps_relevant_navigation_and_attribution(self):
        instance = site.Site.__new__(site.Site)
        for lang, label in (("zh", "可灵 Kling"), ("en", "Kling")):
            with self.subTest(lang=lang):
                door = unescape(instance.video_door(lang, "kling", label))
                self.assertNotIn("seedance", door.lower())
                self.assertIn(label, door)
                self.assertIn('href="#model-skills"', door)
                self.assertIn(f"?from=sds-video-kling&lang={lang}", door)
                self.assertIn(f"?from=sds-idea-kling&lang={lang}", door)
        for key, target in site.VIDEO_TARGETS.items():
            door = instance.video_door("en", key)
            self.assertIn(target, door)
            self.assertIn(f"from=sds-video-{key}", door)
            self.assertIn(f"/en/guides/?from=sds-video-{key}&lang=en#draft", unescape(door))
        self.assertIn("/en/guides/?from=sds-home-material&lang=en#draft", unescape(instance.material_door("en")))

    def test_legacy_exercises_never_display_as_assignments(self):
        for mask in range(8):
            with self.subTest(mask=mask):
                guide = {"description": "Fallback"}
                for i, key in enumerate(("example", "exercise", "check")):
                    if mask & (1 << i):
                        guide[key] = f"<{key}>"
                snippet = learning.quick_answer(guide)
                self.assertNotIn('data-edit="example"', snippet)
                self.assertEqual('href="#sources"' in snippet, "example" in guide)
                self.assertEqual('id="example"' in snippet, "example" in guide)
                self.assertEqual("&lt;example&gt;" in snippet, "example" in guide)
                self.assertNotIn("&lt;exercise&gt;", snippet)
                self.assertNotIn("&lt;check&gt;", snippet)
                if not mask:
                    self.assertEqual(snippet, "")

    def test_guide_answer_is_copyable_and_precedes_the_example(self):
        guides, _ = learning.contents()
        for slug, guide in guides.items():
            with self.subTest(slug=slug):
                self.assertFalse({"exercise", "check"} & guide.keys())
                if slug in (learning.FIRST_FILM, learning.workshops.CAST, *learning.workshops.LESSONS):
                    continue
                self.assertTrue(guide["goal"] and guide["prompt"] and guide["example"])
                result = learning.quick_answer(guide)
                self.assertIn('data-copy="quick-text"', result)
                self.assertLess(result.index('id="quick-text"'), result.index('id="example"'))
                self.assertNotIn("动手练习", result)

    def test_sample_is_labeled_as_an_excerpt(self):
        instance = site.Site.__new__(site.Site)
        resources = learning.resources(instance, "zh")
        self.assertRegex(resources, re.compile('/templates/vertical-drama-script/#storyboard[^>]+>看分镜节选'))
        self.assertNotIn("完整分镜", resources)


if __name__ == "__main__":
    unittest.main()
