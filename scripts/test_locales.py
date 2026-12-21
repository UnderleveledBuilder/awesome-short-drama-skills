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
        self.assertTrue(all(guides[slug][k] for k in ("goal", "example")))
        self.assertFalse({"exercise", "check"} & guides[slug].keys())
        text = (site.WEB / "content" / "zh" / f"guides__{slug}.html").read_text(encoding="utf-8")
        self.assertIn("\n△", guides[slug]["example"])  # Even a short script opens as a draft.
        assets = re.findall(r'<a href="(/static/rain-[a-z]+[.]png)" download>', text)
        self.assertEqual(len(set(assets)), 4)
        for asset in assets:
            image = (site.WEB / asset[1:]).read_bytes()
            self.assertTrue(image.startswith(b"\x89PNG"))
            self.assertEqual([int.from_bytes(image[i:i + 4], "big") for i in (16, 20)], [1600, 900])
        self.assertEqual(text.count("<!-- shot-lab -->"), 1)
        ids = re.findall(r'\bid="([^"]+)"', text + lesson.shot_lab())
        self.assertEqual(len(ids), len(set(ids)))
        for anchor in ("watch", "snow", "reframe", "ball", "first-take", "reaction"):
            self.assertIn(anchor, ids)
        self.assertIn('href="/static/blocking.svg" download', text)
        self.assertTrue((site.WEB / "static" / "blocking.svg").is_file())
        # Each demonstration now opens the matching part of the lesson on-site.
        demonstrations = text.split('id="watch"', 1)[1].split('</p>', 1)[0]
        self.assertEqual(set(re.findall(r'href="#([^"]+)"', demonstrations)),
                         {"skin", "opening", "layout", "performance", "sound"})
        opening = text.split('id="opening"', 1)[1].split('</h2>', 1)[0]
        for marker in ("BV1Re8q6zEqQ", "00:05", "00:18", "00:23", "00:38", "00:43"):
            self.assertIn(marker, opening)
        for moment in (173, 184, 228, 290):
            self.assertIn(f"NZog-5vbTTA&amp;t={moment}s", text)
        for control in ("自然融合", "氛围强化", "自然肤质", "颗粒质感", "标准清晰"):
            self.assertIn(control, text)
        for name in ("drummer-night", "drummer-flat"):
            png = (site.WEB / f"static/{name}.png").read_bytes()
            self.assertTrue(png.startswith(b"\x89PNG"))
            self.assertEqual([int.from_bytes(png[i:i + 4], "big") for i in (16, 20)], [1672, 941])
        self.assertTrue((site.WEB / "static/drummer-night.txt").read_text().strip())
        steps, branches = lesson.film_steps(text.split("-->", 1)[1].replace("<!-- shot-lab -->", lesson.shot_lab()))
        chapters = ["story", "practice", "blocking", "texture", "assets", "generate", "editing", "delivery", "analysis"]
        self.assertEqual(re.findall(r'data-chapter="(.*?)"', steps), chapters)
        self.assertEqual(re.findall(r'data-step-id="(.*?)"', branches), chapters)
        for leaf in re.findall(r'href="#([^"]+)"', branches):
            self.assertEqual(steps.count(f'id="{leaf}"'), 1)
        self.assertEqual(text.count("<pre data-render"), 2)
        parts = lesson.excerpts(text, slug)
        combined = re.findall(r'data-copy="(excerpt-\d+) (excerpt-\d+)"', parts)
        self.assertEqual(len(combined), len(lesson.SHOTS))
        self.assertEqual(len({shot for _, shot in combined}), len(lesson.SHOTS))
        for shared, shot in combined:
            self.assertIn(f'id="{shared}"><pre data-shared', parts)
            self.assertIn(f'id="{shot}"><pre data-shot', parts)

    def test_timeline_also_reads_without_javascript(self):
        lab = site.learning.shot_lab()
        durations = [int(x) for x in re.findall(r'<figure id="shot-\d+" data-seconds="(\d+)">', lab)]
        self.assertEqual(durations, [3, 2, 4, 3, 3])
        self.assertEqual(sum(durations), 15)
        self.assertEqual(sum(durations) - durations[2], 11)
        for n in range(1, len(durations) + 1):
            self.assertEqual(lab.count(f'aria-controls="shot-{n}"'), 1)
            self.assertEqual(lab.count(f'id="shot-{n}"'), 1)
        self.assertNotIn("<!-- shot-lab -->", lab)


if __name__ == "__main__":
    unittest.main()
