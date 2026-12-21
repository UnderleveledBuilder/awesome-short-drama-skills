"""Offline regression tests for extraction, publication gates and localized HTML."""
from __future__ import annotations

import functools
import json
import re
import tempfile
import unittest
from types import SimpleNamespace
from pathlib import Path
from unittest.mock import patch

import build_site as site
from locales import Body, Catalog, LANGS, localized_url


class TranslationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.catalog = Catalog(self.root)

    def test_placeholders_and_missing(self):
        self.catalog.translations["de"] = {
            "已更新 {0} 个项目，共 {1} 个": "Von {1} Projekten wurden {0} aktualisiert.",
            "第 {0} 轮": "Runde",
            "成功": "",
            "这是一段没有翻译的中文教程": "这是一段没有翻译的中文教程",
        }
        tr = functools.partial(self.catalog.translate, lang="de", path="/")
        self.assertEqual(tr("已更新 20 个项目，共 80 个"), "Von 80 Projekten wurden 20 aktualisiert.")
        self.assertEqual(tr("已更新 21 个项目，共 81 个"), "Von 81 Projekten wurden 21 aktualisiert.")
        for source in ("第 4 轮", "成功", "全新", "这是一段没有翻译的中文教程"):
            tr(source)
        self.assertEqual(set(self.catalog.missing["de"]), {"第 {0} 轮", "成功", "全新", "这是一段没有翻译的中文教程"})
        with self.assertRaisesRegex(SystemExit, "de .*4 条"):
            self.catalog.check()

    def test_text_html_code_and_origins(self):
        original = '<pre translate="no">一字不动 &lt;script&gt; &amp; &#x27;</pre>'
        fragment = ('<input placeholder="点子" aria-label="点子"><button data-i18n-ok="好了">复制</button>'
                    '<a href="/guides/install/#part-1">安装</a>'
                    '<code>npx skills add Owner/Repo</code>'
                    '<input type="hidden" name="lang" value="zh">' + original)
        self.catalog.translations["de"] = {"点子": '"Idee"', "好了": "Fertig!", "复制": "<b>", "安装": "Installation"}
        result = Body(fragment, "/guides/").render(
            functools.partial(self.catalog.translate, lang="de", path="/guides/"), "de", site.BASE, site.WRITE_URL)
        self.catalog.check()
        self.assertIn('placeholder="&quot;Idee&quot;" aria-label="&quot;Idee&quot;"', result)
        self.assertIn('data-i18n-ok="Fertig!">&lt;b&gt;', result)
        self.assertIn('href="/de/guides/install/#part-1">Installation', result)
        self.assertIn('name="lang" value="de"', result)
        self.assertIn(original, result)
        self.assertIn('<code>npx skills add Owner/Repo</code>', result)

    def test_spaces_around_localized_links_and_code(self):
        self.catalog.translations["pt-BR"] = {
            "总之": "Resumo:", "查看": "Leia", "本页": "isto", "了解": "agora", "# 安装": "Instalar",
        }
        text = '<p><b>总之</b>查看<a href="#x">本页</a>了解。</p><code># 安装\nnpx skills add A/B</code>'
        self.catalog.translations["pt-BR"]["了解。"] = "agora."
        result = Body(text, "/").render(
            functools.partial(self.catalog.translate, lang="pt-BR", path="/"), "pt-BR", site.BASE, site.WRITE_URL)
        self.catalog.check()
        self.assertEqual(re.sub("<[^>]+>", "", result.split("</p>")[0]), "Resumo: Leia isto agora.")
        self.assertIn("# Instalar\nnpx skills add A/B", result)

    def test_route_rewriting(self):
        def local(link):
            return localized_url(link, "pt-BR", site.BASE, site.WRITE_URL)
        for link in ("#part-2", "/data.json", "/static/x.js", "https://other.example/en/?lang=en#start"):
            self.assertEqual(local(link), link)
        self.assertEqual(local("/en/guides/?q=1#part-2"), "/pt-br/guides/?q=1#part-2")
        self.assertEqual(local("/evals/round-1/"), "/pt-br/evals/round-1/")
        self.assertEqual(local("/pt-br/"), "/pt-br/")
        self.assertEqual(local("/guides/?from=sds-video-kling&lang=zh#draft"),
                         "/pt-br/guides/?from=sds-video-kling&lang=pt-BR#draft")
        self.assertEqual(local(site.WRITE_URL + "sample?lang=zh&skill=Org/Repo&from=sds-nav#idea=a%20b"),
                         site.WRITE_URL + "sample?skill=Org/Repo&from=sds-nav&lang=pt-BR#idea=a%20b")

    def test_new_chinese_source_and_edited_paragraph(self):
        # A new page has no language-specific template or registration in Python.
        content = self.root / "content" / "zh"
        content.mkdir(parents=True)
        (self.root / "static").symlink_to(site.WEB / "static", target_is_directory=True)
        source = content / "guides__new-lesson.html"
        source.write_text("<!--\ntitle: 测试课程\ndescription: 说明\nreference: 编辑部 · 访谈记录 | 台词的原始语境。\n-->\n<p>一句台词</p>", encoding="utf-8")
        (content / "manual.html").write_text("<!--\ntitle: 新说明\ndescription: 说明页\n-->\n<p>新文章</p>", encoding="utf-8")
        data = SimpleNamespace(skills=[], samples=[], index={}, indexed=[], ignored=[], updated="2026-10-17")
        with patch.object(site, "WEB", self.root), patch.object(site.learning, "WEB", self.root):
            sample = site.Site(data)
            sample.dist = self.root / "out"
            sample.extract = False
            sample.footers = dict.fromkeys(LANGS, "")
            sample.content_pages("zh")
            sample.render_pages()
            sample.catalog.save_missing(self.root / "work")
            queue = json.loads((self.root / "work/de.json").read_text(encoding="utf-8"))
            self.assertEqual(queue["新文章"], "/manual/")
            self.assertEqual(queue["台词的原始语境。"], "/guides/new-lesson/")
            self.assertEqual(queue["一句台词"], "/guides/new-lesson/")
            for lang, item in LANGS.items():
                route = "/guides/new-lesson/"
                page = (sample.dist / site.url(lang, route).lstrip("/") / "index.html").read_text(encoding="utf-8")
                self.assertIn(f'<html lang="{item["hreflang"]}">', page)
                self.assertIn(f'<link rel="canonical" href="{site.abs_url(lang, route)}">', page)
                self.assertEqual(page.count('rel="alternate" hreflang='), len(LANGS) + 1)
                for k in LANGS:
                    self.assertIn(f'href="{site.abs_url(k, route)}"', page)
                ld = [json.loads(v) for v in re.findall(r'<script type="application/ld\+json">(.*?)</script>', page)]
                self.assertEqual(ld[0]["inLanguage"], item["hreflang"])
                self.assertEqual(ld[0]["mainEntityOfPage"], site.abs_url(lang, route))
            with self.assertRaises(SystemExit):
                sample.catalog.check()
            # Simulate approved fixtures for all keys, then edit just one paragraph.
            source.write_text(source.read_text(encoding="utf-8").replace("一句台词", "另一句台词"), encoding="utf-8")
            updated = site.Site(data)
            updated.extract = True
            updated.footers = sample.footers
            for lang, queue in sample.catalog.missing.items():
                updated.catalog.translations[lang] = {key: lang + " " + key for key in queue}
            updated.content_pages("zh")
            updated.render_pages()
            self.assertEqual(updated.catalog.missing["zh"], {})
            for lang in LANGS.keys() - {"zh"}:
                self.assertEqual(updated.catalog.missing[lang], {"另一句台词": "/guides/new-lesson/"})



class FilmLessons(unittest.TestCase):
    def test_cases_are_reachable_and_have_a_practical_lesson(self):
        lesson = site.learning
        guides, routes = lesson.contents()
        self.assertIn(lesson.FIRST_FILM, routes["cases"])
        home = lesson.film_shelf(guides, routes["cases"])
        self.assertIn('id="cases"', home)
        for slug in routes["cases"]:
            self.assertIn(lesson.guide_url(slug), home)
        slug = lesson.FIRST_FILM
        self.assertTrue(guides[slug]["goal"])
        self.assertFalse({"exercise", "check", "example"} & guides[slug].keys())
        text = (site.WEB / "content" / "zh" / f"guides__{slug}.html").read_text(encoding="utf-8")
        ids = re.findall(r'\bid="([^"]+)"', text)
        self.assertEqual(len(ids), len(set(ids)))
        for anchor in ("watch", "snow", "reframe", "ball", "first-take", "reaction", "shot-lab", "film"):
            self.assertIn(anchor, ids)
        from creator_watch import CHAPTERS, entry
        from references import render
        sources = render(guides[slug]["references"]) + ''.join(map(entry, CHAPTERS))
        self.assertNotRegex(text, r"youtube\.com|bilibili\.com|x\.com/|/watch/")
        for source in ("BV1Re8q6zEqQ/?t=23", "BV1jLug6LEgp/?t=17", "BV1Tnum6qEB5/?t=202",
                       "m7EcEne_d8Y&amp;t=118s", "m7EcEne_d8Y&amp;t=265s", "BV1kZHK6VEgZ/?t=100"):
            self.assertIn(source, sources)
        for moment in (173, 184, 228, 290):
            self.assertIn(f"NZog-5vbTTA&amp;t={moment}s", sources)
        for control in ("自然融合", "氛围强化", "自然肤质", "颗粒质感", "标准清晰"):
            self.assertIn(control, text)
        steps, branches = lesson.film_steps(text.split("-->", 1)[1])
        chapters = ["story", "practice", "blocking", "texture", "assets", "generate", "editing", "delivery", "analysis"]
        self.assertEqual(re.findall(r'data-chapter="(.*?)"', steps), chapters)
        self.assertEqual(re.findall(r'data-step-id="(.*?)"', branches), chapters)
        for leaf in re.findall(r'href="#([^"]+)"', branches):
            self.assertEqual(steps.count(f'id="{leaf}"'), 1)
        self.assertEqual(text.count("<pre data-render"), 3)
        parts = lesson.excerpts(text, slug)
        for target in range(1, 7):
            self.assertIn(f'data-copy="excerpt-{target}"', parts)
        self.assertEqual(len(re.findall("<pre[^>]*>[^<]*【", text)), 6)

    def test_lesson_examples_have_sources_and_never_embed_in_house_samples(self):
        banned = r"雨夜排练厅|巡演名额|鼓手|门后的第三声|士兵举枪|验血|巨门|drummer-|rehearsal|sample/storyboard|/static/rain-"
        guides, _ = site.learning.contents()
        for slug, meta in guides.items():
            text = (site.WEB / "content" / "zh" / f"guides__{slug}.html").read_text()
            self.assertTrue(meta["references"], slug)
            self.assertNotRegex(text + json.dumps(meta, ensure_ascii=False), banned)
            if meta.get("example"):
                block = site.learning.example_block(meta)
                self.assertIn('href="#sources"', block)
                self.assertNotRegex(block, "data-copy|learn-edit")
        for slug in ("foyege-ai-film", "character-design"):
            refs = guides[slug]["references"]
            for ref in refs:
                if ref["source"].startswith("即梦 · Seed3D 3.0"):
                    self.assertNotIn("url", ref, "identify vendor documentation without a competitor link")
                    self.assertIn("@", ref["supports"])
                else:
                    self.assertTrue(ref.get("url", "").startswith("https://"), ref)
            self.assertTrue(any("BV1bKnw6zEsV" in r["url"] for r in refs))

    def test_original_clips_are_reachable_without_javascript(self):
        from creator_watch import CHAPTERS, entry
        stamps = [173, 184, 228, 290, 105, 118, 265, 100]
        self.assertEqual([row[3] for row in CHAPTERS], stamps)
        self.assertEqual(len(set(r[0] for r in CHAPTERS)), len(stamps))
        self.assertEqual([row[-1] for row in CHAPTERS],
                         ["image-prompt", "watch", "references", "motion", "camera-move", "snow", "snow", "ball"])
        for row in CHAPTERS:
            key, vid, bili, start, _, _, anchor = row
            html = entry(row)
            self.assertIn(f'id="source-{key}"', html)
            self.assertIn(f'href="https://www.youtube.com/watch?v={vid}&amp;t={start}s"', html)
            if bili:
                self.assertIn(f'https://www.bilibili.com/video/{bili}/?t={start}', html)
            self.assertIn(f'href="/guides/foyege-ai-film/#{anchor}"', html)
            self.assertNotIn("download", html)


if __name__ == "__main__":
    unittest.main()
