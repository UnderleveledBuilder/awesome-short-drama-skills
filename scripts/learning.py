"""The learning centre is built as plain HTML. JS adds local tools and search."""
from __future__ import annotations

import json
import re
from html import escape as e, unescape
from pathlib import Path

import creator_library
import process_tree
import workshops
import references

WEB = Path(__file__).resolve().parents[1] / "web"

# A guide belongs to a single reading order, independent of its editorial type.
ROUTES = {
    "first-scene": ("我只有一个点子", "写出第一场戏", (
        "how-to-pick-short-drama-topic", "write-script-with-ai", "vertical-drama-script-format", "short-drama-hooks")),
    "storyboard": ("我有剧本", "拆成分镜和视频提示词", (
        "seedance-prompt-guide", "seedance-multi-shot-tested", "seedance-face-rules-tested")),
    "compare": ("我在选模型", "对比效果、时间和开销", (
        "best-ai-model-for-short-drama-scripts", "ai-script-cost-and-wait", "ways-to-ask-ai-for-a-script")),
    "series": ("我想写长剧", "从选题排到每一集", (
        "ai-topic-skills-tested", "60-episode-outline-tested", "common-ai-script-problems")),
    "tools": ("我想用 Skill", "挑选、安装和验证", (
        "what-is-an-agent", "what-is-an-agent-skill", "what-is-a-short-drama-skill", "how-to-choose",
        "install", "does-a-skill-help")),
    "production": ("我刚接触短剧", "了解制作和发行", (
        "what-is-ai-short-drama", "what-is-seedance", "can-ai-short-drama-make-money")),
    "casting": ("我要设计角色", "选角、定妆和换装", (workshops.CAST,)),
    "video": ("我要生成视频", "按模型查图生视频参数", workshops.LESSONS),
    # The case shelf is separate from the reading routes.
    "cases": ("影片拆解", "顶级 AI 影片拆解", ()),
}
CATEGORIES = {"basics": "入门", "tested": "实测", "skills": "Skill 指南", "films": "案例"}
FIRST_FILM = "foyege-ai-film"
# Section numbers point at the published examples and test tables, not new summaries.
RESOURCES = {
    "模板与范例": (
        ("一场戏的空白模板", "vertical-drama-script-format", 7),
        ("开头和集尾钩子", "short-drama-hooks", 3),
        ("按秒拆分镜头", "seedance-prompt-guide", 7)),
    "查实测数据": (
        ("写剧本的模型盲测", "best-ai-model-for-short-drama-scripts", 2),
        ("每一步的花费和等待", "ai-script-cost-and-wait", 2),
        ("60 集大纲盲测", "60-episode-outline-tested", 2)),
}


def contents():
    """Keep old articles and new daily how-to entries in the same directory."""
    source = WEB / "learn" / "lessons.json"
    snippets = json.loads(source.read_text(encoding="utf-8")) if source.exists() else {}
    citations = references.catalog(WEB)
    guides = {}
    for item in sorted((WEB / "content" / "zh").glob("guides__*.html")):
        slug = item.stem.removeprefix("guides__")
        head, _, _body = item.read_text(encoding="utf-8").partition("-->")
        fields = {a.strip(): b.strip() for a, b in (line.split(":", 1) for line in head.splitlines() if ":" in line)}
        fields["references"] = references.collect(citations, slug, head)
        category = {"入门": "basics", "实测": "tested", "案例": "films"}.get(fields.get("kind"), "skills")
        if fields.get("route") == "cases":
            category = "films"
        guides[slug] = {**fields, "category": category, **snippets.get(slug, {})}
    routes = {key: [s for s in slugs if s in guides] for key, (_, _, slugs) in ROUTES.items()}
    for slug, meta in guides.items():
        if not any(slug in group for group in routes.values()):
            key = "cases" if meta["category"] == "films" else meta.get("route", "")
            if key not in routes:
                key = {"basics": "production", "tested": "compare", "skills": "tools"}[meta["category"]]
            routes[key].append(slug)
    if routes["cases"]:
        # The opening study owns the illustrated cover. New studies follow by date.
        routes["cases"].sort(key=lambda slug: (slug != FIRST_FILM, guides[slug].get("updated", "")))
    else:
        del routes["cases"]
    return guides, routes


def guide_url(slug, anchor=""):
    return f"/guides/{slug}/" + (f"#{anchor}" if anchor else "")


# Point to the task the reader came here to do. Use ordinary links so the
# same paths work without JavaScript, including on translated category pages.
STAGE_READING = {
    "market": ("how-to-pick-short-drama-topic", "ai-topic-skills-tested", "can-ai-short-drama-make-money"),
    "structure": ("60-episode-outline-tested", "short-drama-hooks"),
    "character": ("character-design", "seedance-face-rules-tested"),
    "adaptation": ("vertical-drama-script-format", "short-drama-hooks"),
    "drafting": ("write-script-with-ai", "vertical-drama-script-format", "ways-to-ask-ai-for-a-script"),
    "revision": ("common-ai-script-problems", "best-ai-model-for-short-drama-scripts"),
    "production": ("what-is-ai-short-drama", "image-to-video", "foyege-ai-film"),
    "prompt": ("seedance-prompt-guide", "image-to-video", "kling-image-to-video"),
    "storyboard": ("seedance-prompt-guide", "seedance-multi-shot-tested", "foyege-ai-film"),
}
SKILL_READING = {
    "zenstory-ai/drama-skills": ("write-script-with-ai", "how-to-choose"),
    "luojiangyong/muse-video-skill": ("foyege-ai-film", "character-design"),
    "wuwangzhang1216/directorskill": ("seedance-prompt-guide", "image-to-video"),
}


def related_reading(slugs):
    if not slugs:
        return ""
    guides, _ = contents()
    links = [f'<a href="{guide_url(s)}">{e(guides[s]["crumb"])}</a>' for s in slugs]
    return '<p class="related-guides"><strong>相关教程</strong>　' + " · ".join(links) + "</p>"


def route_menu(guides, routes):
    out = []
    for n, (key, group) in enumerate(routes.items(), 1):
        if key == "cases":
            continue
        start, goal, _ = ROUTES[key]
        links = "".join(
            f'<li><a data-step="{slug}" href="{guide_url(slug)}">{e(guides[slug]["title"])}</a></li>'
            for slug in group)
        out.append(f"""
        <details class="learn-route" id="{key}">
          <summary><span class="learn-no">{n:02}</span><b>{start}</b><span>{goal}</span>
            <small>{len(group)}</small></summary>
          <ol>{links}</ol>
        </details>""")
    return "".join(out)


def storyboard():
    return ('<img src="/static/learning.svg" width="640" height="360" '
            'alt="分镜示意图。夜里的楼道，送餐员低头看手机。特写，一把悬在半空的钥匙。">')


def film_art(frame, alt, annotated=False):
    # Keep the text in the page, where the same language catalog can translate it.
    sprite = "/static/learning.rain.svg"
    # Additional hand-drawn poses are exposed only in a reader-initiated preview.
    poses = {"wide": ("speaking", "alert"), "breath": ("in", "out"),
             "cover": ("up", "flip", "push"), "handle": ("start", "taken")}
    beats = "".join(f'<use class="film-pose {frame}-{name}" href="{sprite}#{frame}-{name}"></use>'
                    for name in poses.get(frame, ())) if annotated else ""
    marks = f'<use class="film-lines" href="{sprite}#notes-{frame}"></use>' if annotated else ""
    return (f'<svg class="film-art" viewBox="0 0 800 450" role="img" aria-label="{e(alt)}">'
            f'<use href="{sprite}#{frame}"></use>{beats}{marks}</svg>')


# Original training storyboard. These are exercise beats, never timecodes of the film.
SHOTS = (
    ("wide", 3, "0–3 秒 · 双人中景", "我没选上。",
     "鼓手在左，搭档在右。两人之间放一把收起的伞，伞柄朝右。",
     "镜头和眼睛一样高。左边窗光冷，右后台灯暖。分别试试说完再切和尾音跨镜，雨声从头铺到尾。"),
    ("message", 2, "3–5 秒 · 手机特写", "你入选巡演了。",
     "鼓手手边的手机亮了。屏幕留白，录取通知在剪辑时加上。",
     "裁到只剩桌面和手机，观众先知道她赢了。短信另加字幕，短到两秒能读完。"),
    ("breath", 4, "5–9 秒 · 鼓手近景", "",
     "她松一口气，嘴角刚动，抬眼看向右侧的搭档，又收住了。",
     "让肩膀先落，再动嘴角。视线从手机抬到画面右边，给她一拍收住笑意，别急着切走。"),
    ("cover", 3, "9–12 秒 · 双人中近景", "",
     "机位仍在桌子同一侧，鼓手把手机翻扣，手转向伞。",
     "搭档留在右侧看她。等手机扣响，手刚推伞就切，下一镜接着往右推。"),
    ("handle", 3, "12–15 秒 · 桌面特写", "",
     "鼓手从左边推出伞柄。搭档的手在右边停了半拍，才接过来。",
     "让推伞方向接上上一镜。留出两只手之间的空隙，等对方伸手再收尾，只留雨声。"),
)


def reaction_art(label, take="a", annotated=False):
    # Only the smile changes timing. Keep the same eyeline, head and shoulders in both takes.
    sprite = "/static/learning.rain.svg"
    poses = ("breath-in", "breath-loose") + (
        ("breath-smile", "breath-glance", "breath", "breath-out") if take == "a" else
        ("breath-loose", "breath-neutral", "breath-out", "breath"))
    still = 4 if annotated else 5
    cels = "".join(f'<use class="reaction-cel {name}{" is-current" if i == still else ""}" '
                   f'href="{sprite}#{name}"></use>' for i, name in enumerate(poses))
    marks = f'<use class="film-lines" href="{sprite}#notes-breath"></use>' if annotated else ""
    return (f'<svg class="film-art" viewBox="0 0 800 450" role="img" aria-label="{e(label)}">'
            f'{cels}{marks}</svg>')


def reaction_pair():
    a, b = "A · 看见搭档就收住笑", "B · 看见搭档才笑起来"
    steps = ("低头看手机", "肩膀放松", "留意嘴角", "眼睛先转", "再抬头", "看她有没有收住笑")
    labels = "".join(f'<span hidden>{label}</span>' for label in steps)
    return f"""<section class="reaction-pair" id="reaction">
        <h3>第 3 镜 · 她朝谁笑？</h3>
        <div class="reaction-view">
          <figure data-take="a">{reaction_art(a)}<figcaption>{a}</figcaption></figure>
          <figure data-take="b">{reaction_art(b, "b")}<figcaption>{b}</figcaption></figure>
          <div class="reaction-controls" hidden>
            <button type="button" data-run="a" data-i18n-stop="停止">播放 A · 4 秒</button>
            <button type="button" data-run="b" data-i18n-stop="停止">播放 B · 4 秒</button>
            <button type="button" data-run="both" data-i18n-stop="停止">一起播放 · 4 秒</button>
            <label>拖动对比<input type="range" min="0" max="40" value="40"></label>
            <div class="reaction-time"><time></time><span>{labels}</span></div>
          </div>
        </div>
        <p>B 容易让人以为她在嘲笑搭档。试把“看向搭档，露出笑意”改成“低头时嘴角轻轻抬起，眼睛先转，头再跟上，看见搭档就抿回笑”。</p>
        <p>这组手绘分镜只示意剪辑节奏，未调用视频模型。</p>
      </section>"""


def shot_lab():
    tabs, frames = [], []
    for number, (frame, seconds, name, line, alt, tip) in enumerate(SHOTS, 1):
        tabs.append(f'<button type="button" aria-controls="shot-{number}" aria-label="{name}">{number:02}</button>')
        caption = f'<span class="film-sub">{line}</span>' if line else ""
        art = reaction_art(alt, annotated=True) if frame == "breath" else film_art(frame, alt, annotated=True)
        frames.append(f"""<figure id="shot-{number}" data-seconds="{seconds}">
          <div class="film-still">{art}{caption}</div>
          <figcaption><b>{name}</b><p>{alt}</p><p>{tip}</p></figcaption>
        </figure>""")
    return f"""<section class="film-lab">
      <h3 id="shot-lab">镜头图解 · 雨夜排练厅</h3>
      <p>两位乐手争一个巡演名额。保留鼓手的反应镜头，观众才能看到她从高兴到收住笑的变化。</p>
      <div class="film-board">
        <div class="film-tabs" hidden>
          {"".join(tabs)}
          <label><input type="checkbox"> 显示光线和视线</label>
        </div>
        <div class="film-controls" hidden>
          <button class="btn" type="button" data-play="full" data-i18n-stop="停止">播放 15 秒</button>
          <button class="btn" type="button" data-play="short" data-i18n-stop="停止">跳过第 3 镜播 11 秒</button>
          <label><input type="checkbox" data-audio autocomplete="off"> 开启模拟音效</label>
          <label><input type="checkbox" data-bridge checked> 让尾音跨镜</label>
        </div>
        <div class="film-cues" hidden>
          <div class="film-track" aria-hidden="true"><span>01</span><span>02</span><span>03</span><span>04</span><span>05</span><i></i></div>
          <div class="film-word"><b>“上”的尾音</b><span>+0.4″</span></div>
          <div class="film-impact">手机扣桌</div>
        </div>
        {"".join(frames)}
      </div>
      <p class="film-audio-note" hidden>图解和声音都是本站的模拟示范。打开音效，听雨声和手机扣桌声。短音代替“上”的尾音，勾选跨镜后，它会在手机出现后再响 0.4 秒。</p>
      <p class="film-audio-error" role="status" hidden>当前浏览器无法播放模拟音效，仍可看画面和声音标记。</p>
      <details class="film-compare">
        <summary>剪掉反应镜头，会少看见什么？</summary>
        <p>短信后直接切到扣手机和递伞，她看起来一直在替搭档着想。多留四秒，观众才有机会看到她先松了口气。把片子给朋友看，不解释，听听他怎么说。</p>
      </details>
      {reaction_pair()}
    </section>"""


def film_shelf(guides, cases):
    feature, *others = cases
    image = ""
    demo = ""
    if feature == FIRST_FILM:
        image = ('<img src="/static/drummer-night.png" width="1672" height="941" loading="lazy" '
                 'alt="雨夜排练厅，左侧窗光落在女鼓手脸上，右侧几根短发被暖灯照亮。">')
        demo = f'<a href="{guide_url(feature, "texture")}">学做写实近景 →</a>'
    more = "".join(f'<li><a href="{guide_url(s)}">{e(guides[s]["title"])}</a></li>' for s in others)
    return f"""<section id="cases" class="film-shelf">
        <h2>{ROUTES["cases"][1]}</h2>
        <div class="film-lead">
          <a href="{guide_url(feature)}">
            {image}
            <h3>{e(guides[feature]["title"])}</h3>
          </a>
          <div class="learn-row">
            <a href="{guide_url(feature)}">读案例 →</a>
            {demo}
          </div>
        </div>
        {f"<ul>{more}</ul>" if more else ""}
      </section>"""


def film_related(guides, cases, key):
    if not cases or key == "cases":
        return ""
    feature = cases[0]
    return (f'<p class="film-related"><a href="/guides/#cases">{ROUTES["cases"][1]}</a>'
            f'<a href="{guide_url(feature)}">{e(guides[feature]["title"])} →</a></p>')


def tool_picker(site, lang):
    sample = e(site.write_href(lang, "sds-guide-pick-scene", "sample/storyboard"))
    agent = site.fill("{{agent}}", lang)
    return f"""<section id="pick" class="learn-picker">
        <h2>我该用什么？</h2>
        <div>
          <details>
            <summary>不会写代码，想先看故事能不能成立</summary>
            <p>在本站的<a href="#write">{agent}</a>写一句话，先看三份方案。挑一份你想追下去的，对照<a href="/guides/short-drama-hooks/#part-3">开头范例</a>检查第一幕。这里只写文字，想直接出片请看<a href="/type/platform/">制作平台</a>。</p>
          </details>
          <details>
            <summary>有能装 Skill 的智能体，想自己跑</summary>
            <p>先看<a href="/skills/zenstory-ai/drama-skills/">drama-skills</a>。核对许可证和脚本，按<a href="/guides/install/">安装指南</a>用同一点子各写一次，跟没装时的稿子比。只有聊天框的话，<a href="/guides/does-a-skill-help/#part-4">贴原文不一定有同样效果</a>。</p>
          </details>
          <details>
            <summary>已经有剧本，要拆分镜</summary>
            <p>先看<a href="{sample}">分镜节选</a>，再<a href="#draft">贴一场戏</a>。要在自己的智能体里做，可以试 <a href="/skills/eternityspring/shuohao-skills/">novel-storyboard</a>。分镜只规划镜头，拍摄时还要<a href="/guides/seedance-multi-shot-tested/#part-4">检查道具和站位</a>。</p>
          </details>
          <details>
            <summary>预算有限，想核对结果再选</summary>
            <p>先用 DeepSeek V4.1 Flash 写一场，再拿同一场对照<a href="/guides/best-ai-model-for-short-drama-scripts/#part-2">模型盲读结果</a>。<a href="/guides/ai-script-cost-and-wait/#part-2">测试账单</a>是当时的接口成本，不含出视频。挑 Skill 还可以复查<a href="/evals/round-1/">匿名稿和判决</a>。</p>
          </details>
        </div>
      </section>"""


def resources(site, lang, extra=""):
    groups = ""
    for label, rows in RESOURCES.items():
        links = "".join(f'<li><a href="{guide_url(slug, f"part-{n}")}">{title}</a></li>'
                        for title, slug, n in rows)
        groups += f'<h3>{label}</h3><ul>{links}</ul>'
    sample = e(site.write_href(lang, "sds-guide-sample", "sample/storyboard"))
    return f"""<aside class="learn-resources" id="resources">
        {groups}
        <h3>选工具</h3>
        <ul>
          <li><a href="/evals/">Skill 盲测与原稿</a></li>
          <li><a href="/stage/">按制作阶段找 Skill</a></li>
          <li><a href="/model/">按视频模型找 Skill</a></li>
          <li><a href="/packs/">推荐组合</a></li>
          <li><a href="/glossary/">短剧术语表</a></li>
        </ul>
        <a class="btn" href="{sample}">看分镜节选 ↗</a>
        {extra}
      </aside>"""


def catalog(guides, routes):
    sections = []
    kinds = ""
    for category, label in CATEGORIES.items():
        if category == "films" and "cases" not in routes:
            continue
        kinds += f'<option value="{category}">{label}</option>'
        items = []
        for key, group in routes.items():
            for slug in group:
                guide = guides[slug]
                if guide["category"] != category:
                    continue
                goal = guide.get("goal") or guide["description"]
                items.append(f"""
                <li data-guide="{slug}" data-route="{key}">
                  <a href="{guide_url(slug)}">
                    <span class="learn-item-title">{e(guide["title"])}</span>
                    <span class="learn-outcome">{e(goal)}</span>
                  </a>
                </li>""")
        sections.append(f'<section id="{category}" data-category><h3>{label}</h3><ul>{"".join(items)}</ul></section>')
    stages = "".join(f'<option value="{key}">{ROUTES[key][1]}</option>' for key in routes)
    return f"""
      <div class="learn-library" id="library">
        <div class="learn-row">
          <h2>全部教程</h2>
          <span role="status"><span data-count>{len(guides)}</span> / {len(guides)}</span>
        </div>
        <form class="learn-filter" role="search" hidden>
          <input type="search" aria-label="搜索教程" placeholder="搜标题、提示词或要点" autocomplete="off">
          <select name="stage" aria-label="制作目标"><option value="">所有目标</option>{stages}</select>
          <select name="kind" aria-label="教程类型"><option value="">所有类型</option>{kinds}</select>
          <button type="reset">重置</button>
        </form>
        <p class="learn-empty" hidden>没找到匹配的教程。换个关键词，或重置筛选。<br>
          <a href="/model/">按视频模型找 Skill</a> · <a href="/stage/">按制作阶段找 Skill</a></p>
        {"".join(sections)}
      </div>"""


def index_headings(body, sources, lang, translate):
    """Use the actual lesson source, including articles edited separately in English."""
    def row(match):
        pages = sources.get(guide_url(match[1]), {})
        lesson = pages.get(lang) or pages.get("zh")
        if not lesson:
            return match[0]
        prose = lesson["body"].partition('<div class="prose">')[2].partition('<section id="practice">')[0]
        headings = re.findall(r"<h[23]\b[^>]*>(.*?)</h[23]>", prose, re.S)
        terms = " ".join(translate(unescape(re.sub("<[^>]+>", "", title))) for title in headings)
        return f'{match[0]} data-sections="{e(terms)}"'

    return re.sub(r'<li data-guide="([^"]+)"', row, body)


def guides_index(site, lang):
    guides, routes = contents()
    title = "AI 影片学习中心"
    cases = routes.get("cases", [])
    watch = f'<a class="film-jump" href="{guide_url(cases[0])}">弗曳哥 · 电影质感</a>' if cases else ""
    cover = f"""
        <a class="learn-cover" href="{guide_url("vertical-drama-script-format", "part-1")}">
          {storyboard()}
          <div>
            <span>剧本选读 · 分镜示意</span>
            <p>外卖员发现，这个月送的每一单，备注都是死人的遗言。</p>
            <span>读这一场戏 →</span>
          </div>
        </a>
    """
    body = f"""<div class="learning learn-index">
      <div class="learn-row learn-mast">
        {site.h1(lang, title)}
        <nav><a href="/watch/rehearsal/">看 15 秒成片</a><a href="/templates/vertical-drama-script/">剧本和分镜模板</a><a href="/tools/">免费创作工具</a>{watch}<a href="#library">全部教程</a><a href="#pick">选 Skill</a></nav>
      </div>
      <p class="learn-return" hidden>最近查看 <a></a></p>
      {process_tree.render()}
      <details class="more-routes">
        <summary>按主题浏览</summary>
        <div class="learn-feature">
          <section>
            <h2>按需求查找</h2>
            {route_menu(guides, routes)}
          </section>
          {film_shelf(guides, cases) if cases else cover}
        </div>
      </details>
      {tool_picker(site, lang)}
      <details class="more-routes article-list">
        <summary>全部教程和资料</summary>
        <div class="learn-columns">
          {catalog(guides, routes)}
          {resources(site, lang, cover if cases else "")}
        </div>
      </details>
      {writing_desk(site, lang, "index")}
    </div>"""
    site.page(lang, "/guides/", title="AI 短剧制作教程：剧本、分镜与图生视频",
              description="从剧本到剪辑，按制作步骤查教程。看 15 秒成片，下载首帧和原片，按视频模型复制提示词。",
              lastmod=max(["2026-12-21", *(g.get("updated", "") for g in guides.values())]),
              body=body, crumbs=[("教程", "/guides/")], wide=True)


def copy_button(target, label="复制"):
    return (f'<button type="button" class="learn-copy" data-copy="{target}" hidden '
            f'data-i18n-ok="已复制" data-i18n-failed="请手动复制">{label}</button>')


def edit_button(target):
    return f'<button type="button" class="learn-edit" data-edit="{target}" hidden>带入编辑器</button>'


def writing_desk(site, lang, slug, draft=False):
    # Reuse the product's current free scope instead of promising a full production.
    from build_site import FREE, SCENE_FREE
    agent = site.fill("{{agent}}", lang)
    # Inline references already use sds-guide-<slug>. Keep the reporting prefix
    # while distinguishing the two new actions from those original links.
    idea_url = e(site.write_href(lang, f"sds-guide-idea-{slug}"))
    draft_url = e(site.write_href(lang, f"sds-guide-draft-{slug}"))
    return f"""<section class="learn-desk write-box" id="write"
        data-i18n-leave="切换语言会清空草稿。要保留文字，请先取消并复制。仍要切换吗？">
        <h2>带稿创作</h2>
        <div class="learn-mode" hidden>
          <label><input type="radio" name="mode" value="idea" {"" if draft else "checked"}> 一句话点子</label>
          <label><input type="radio" name="mode" value="draft" {"checked" if draft else ""}> 我有稿子</label>
        </div>
        <div data-mode="idea">
          <label for="idea">谁想做什么？遇到了什么阻碍？</label>
          <textarea id="idea" rows="3"></textarea>
          <p>{e(FREE[lang])}</p>
          <a class="btn primary" href="{idea_url}">带点子去{agent} →</a>
        </div>
        <div data-mode="draft">
          <label for="draft">粘贴原稿，保留场次、动作和台词的换行。短稿缺少剧本标记时，我们会在转交的副本开头加一行 △。请保留这行，删掉可能会被当成一句话点子。</label>
          <textarea id="draft" rows="5"></textarea>
          <p>带剧本去拆分镜。{e(SCENE_FREE[lang])}。只写文字，视频另做。</p>
          <a class="btn primary" href="{draft_url}">带稿去{agent} →</a>
        </div>
        <p class="learn-too-long" role="alert" hidden>超过 30,000 字，请先选取一段再带过去。</p>
        <div class="learn-row">
          <span>先预览，确认后才开写。本站不保存草稿。</span>
          {copy_button("work", "复制我的版本")}
        </div>
        <noscript>未启用脚本。请先复制文字，再到写作页粘贴。</noscript>
      </section>"""


def section_links(body):
    """Keep published anchor IDs and give unnumbered sections stable cross-language links."""
    links = []

    def heading(match):
        attrs, html = match.groups()
        old_id = re.search(r'\bid=["\']([^"\']+)["\']', attrs)
        anchor = old_id[1] if old_id else f"part-{len(links) + 1}"
        name = unescape(re.sub("<[^>]+>", "", html))
        links.append(f'<li><a href="#{e(anchor)}">{e(name)}</a></li>')
        if not old_id:
            attrs += f' id="{anchor}"'
        return f'<h2{attrs}>{html}</h2>'

    body = re.sub(r"<h2([^>]*)>(.*?)</h2>", heading, body, flags=re.S)
    return body, "".join(links)


def film_steps(body):
    """Keep each step and its section links in the static HTML, including without JS."""
    parts = re.split(r'(?=<h2 id=")', body.strip())
    chapters = [re.match(r'<h2 id="([^"]+)">(.*?)</h2>', part).groups()
                for part in parts if part]
    sections, tree = [], []
    for i, ((key, title), content) in enumerate(zip(chapters, filter(None, parts), strict=True)):
        items = [f'<li><a href="#{key}">从这一步开始</a></li>']

        def topic(match):
            attrs, label = match.groups()
            old = re.search(r'\bid="([^"]+)"', attrs)
            anchor = old[1] if old else f"{key}-{len(items)}"
            if not old:
                attrs += f' id="{anchor}"'
            label_text = e(unescape(re.sub("<[^>]+>", "", label)))
            items.append(f'<li><a href="#{anchor}">{label_text}</a></li>')
            return f'<h3{attrs}>{label}</h3>'

        content = re.sub(r'<h3([^>]*)>(.*?)</h3>', topic, content, flags=re.S)
        number = f"{i + 1:02}" if key != "analysis" else "+"
        tree.append(f"""<details data-step-id="{key}">
            <summary><span>{number}</span><b>{title}</b></summary>
            <ol>{"".join(items)}</ol></details>""")
        back = f'<a href="#{chapters[i-1][0]}">← {chapters[i-1][1]}</a>' if i else ""
        ahead = (f'<a href="#{chapters[i+1][0]}">{chapters[i+1][1]} →</a>'
                 if i + 1 < len(chapters) else '<a href="/guides/">回到制作流程 →</a>')
        sections.append(f"""<section class="film-step" data-chapter="{key}">{content}
            <nav class="step-pager">{back}{ahead}</nav></section>""")
    links = f"""<input type="search" aria-label="搜索本页" placeholder="搜蜡脸、换脸、运镜" hidden>
        <p data-tree-empty role="status" hidden>没找到，换个词试试。</p>
        <div class="film-tree">{"".join(tree)}</div>"""
    return "\n".join(sections), links


def excerpts(body, slug):
    shared = None

    def block(match):
        nonlocal number, shared
        number += 1
        target = f"excerpt-{number}"
        editable = slug in ("vertical-drama-script-format", "short-drama-hooks", "write-script-with-ai")
        together = ""
        if match[1] == "pre":
            attrs = match[0].partition(">")[0]
            if slug == FIRST_FILM:
                editable = "data-render" not in attrs
            if "data-shared" in attrs:
                shared = target
            if "data-shot" in attrs and shared:
                together = copy_button(f"{shared} {target}", "连同公共段复制")
        if slug == "seedance-prompt-guide" and body.count("<h2", 0, match.start()) == 7:
            editable = True
        edit = edit_button(target) if editable else ""
        return (f'<div class="learn-excerpt"><div id="{target}">{match[0]}</div>'
                f'<div class="learn-actions">{copy_button(target)}{together}{edit}</div></div>')

    pattern = r"<(pre|blockquote)\b[^>]*>.*?</\1>"
    number = 0
    return re.sub(pattern, block, body, flags=re.S)


def example_block(guide):
    text = guide.get("example")
    if not text:
        return ""
    return f"""
      <div class="learn-example">
        <div class="learn-row"><h3>示例</h3><div class="learn-actions">
          {copy_button("example", "复制示例")}{edit_button("example")}
        </div></div>
        <p id="example">{e(text)}</p>
      </div>"""


def quick_answer(guide):
    """The copy target contains just the command, never the heading or the worked example."""
    prompt = guide.get("prompt")
    if not prompt:
        return example_block(guide)
    title = "安装命令" if prompt.startswith("npx ") else "提示词"
    return f"""<section class="quick-answer" id="practice">
        <div class="learn-excerpt">
          <div class="learn-row"><h2 id="quick-prompt">{title}</h2>{copy_button("quick-text")}</div>
          <pre id="quick-text">{e(prompt)}</pre>
        </div>
        {example_block(guide)}
      </section>"""


def lesson(site, lang, slug, fields, body, guides_and_routes=None):
    slug = slug.rsplit("/", 1)[-1]
    guides, routes = guides_and_routes or contents()
    guide = guides[slug]
    key = next(k for k, group in routes.items() if slug in group)
    group = routes[key]
    i = group.index(slug)
    goal = e(guide.get("goal") or fields["description"])
    updated = e(fields.get("updated") or site.d.updated)
    body = workshops.render(body)
    cinema = slug == FIRST_FILM
    if cinema:
        body = body.replace("<!-- shot-lab -->", shot_lab(), 1)
        body, links = film_steps(body)
    else:
        body, links = section_links(body)
    body = excerpts(body, slug)
    if slug == "vertical-drama-script-format":
        body = body.replace('</h2>', f"""</h2>
          <figure>{storyboard()}<figcaption>分镜示意 · 先看人，再切到钥匙。</figcaption></figure>""", 1)
    draft = key in ("storyboard", "cases", "video", "casting") or slug in ("vertical-drama-script-format", "common-ai-script-problems")
    shortcuts = ""
    for rows in RESOURCES.values():
        for label, target, n in rows:
            if target == slug:
                shortcuts = f'<a href="#part-{n}">{label}</a>'
    if not shortcuts and guide["category"] == "tested":
        shortcuts = '<a href="#part-1">看实测方法</a>'

    def neighbor(index, label):
        if 0 <= index < len(group):
            other = group[index]
            text = guides[other].get("crumb") or guides[other]["title"]
            return f'<a href="{guide_url(other)}"><small>{label}</small>{e(text)}</a>'
        if key in ("video", "casting"):
            if index < 0:
                return '<a href="/guides/#process-tree">← 返回制作流程</a>'
            return '<a href="/guides/foyege-ai-film/#first-take">回到雨夜戏拍第三镜 →</a>'
        if key == "cases":
            if index < 0:
                return '<a href="/guides/#cases">← 返回影片拆解</a>'
            return '<a href="/guides/seedance-prompt-guide/#part-7">按秒拆分镜头 →</a>'
        return f'<a href="/guides/#{key}"><small>返回主题</small>{ROUTES[key][1]}</a>'

    desk = (f'<details class="guide-editor"><summary>带稿创作</summary>'
            f'{writing_desk(site, lang, slug, draft)}</details>')
    if cinema:
        primary = ('<a class="btn primary" href="#image-prompt">生图提示词</a>'
                   '<a href="#beat">视频提示词</a><a href="#models">模型参数</a><a href="#casting">角色设计</a>'
                   '<a href="#film">看 15 秒成片</a><a href="#motion">看试片</a>'
                   '<a href="#quality-check">排错</a><a href="#story">制作流程</a>')
        body = body.replace("<!-- script-desk -->", example_block(guide) + desk, 1)
        desk = ""
    else:
        if key in ("video", "casting") and not guide.get("prompt"):
            if slug == workshops.HUB:
                primary = '<a href="#choose">模型参数</a><a href="#inputs">首帧与尾帧</a><a href="#samples">看试片</a>'
            elif key == "casting":
                primary = ('<a href="#audition">选角提示词</a><a href="#costume">换装</a>'
                           '<a href="#foyege">弗曳哥选角分析</a>')
            else:
                primary = ('<a href="#prompt">提示词</a><a href="#start">参数和首帧</a>'
                           '<a href="#shoot">正片第三镜</a><a href="/guides/image-to-video/#choose">切换模型</a>')
                if slug == "grok-image-to-video":
                    primary += '<a href="#compare">看试片</a>'
            body = '<span id="practice"></span>' + body
        elif guide.get("prompt"):
            primary = shortcuts
            body = (quick_answer(guide) + '<details class="guide-notes" id="notes">'
                    '<summary>详细步骤与依据</summary>' + body + '</details>')
            links = '<li><a href="#quick-prompt">操作与示例</a></li>' + links
        else:
            primary = shortcuts
            body = '<div id="practice">' + example_block(guide) + '</div>' + body
        links = f'<ol>{links}</ol>'
    # Put the deliverable beside the first relevant action. Preserve the
    # existing in-page anchors for people reading a single-scene example.
    if slug == "seedance-multi-shot-tested":
        primary = '<a href="cut-times.csv" download>下载 11 个切点的实测表</a>' + primary
    if slug in ("vertical-drama-script-format", "write-script-with-ai"):
        primary = '<a href="/templates/vertical-drama-script/">下载一集剧本和分镜模板</a>' + primary
    if slug == workshops.HUB:
        primary = '<a href="/tools/video-models/">筛选视频模型</a>' + primary
    if slug == "ai-script-cost-and-wait":
        primary += '<a href="/tools/production-cost/">计算制作成本</a>'
    return f"""<article class="learning learn-lesson{" film-course" if cinema else ""}" data-lesson="{e(slug)}">
        <header class="learn-heading">
          <div class="learn-row">
            <a href="/guides/#{key}">{ROUTES[key][1]}</a>
            <time datetime="{updated}">{updated}</time>
          </div>
          {site.h1(lang, fields["title"])}
          <p class="lead">{goal}</p>
          {f'<nav>{primary}</nav>' if primary else ""}
        </header>
        <div class="learn-columns">
          <aside class="learn-toc">
            <details open>
              <summary>{"制作流程与知识点" if cinema else "本页目录"}</summary>
              <nav>{links}
                <a href="#sources">参考资料</a>
                <a href="/guides/#process-tree">按制作步骤找问题</a>
                <a href="/glossary/">短剧术语表</a>
              </nav>
            </details>
          </aside>
          <div class="learn-reading">
            <div class="prose">{body}</div>
            {creator_library.links(slug)}
            <p class="updated"><a href="/about/" rel="author"><span translate="no">Awesome Short Drama Skills</span></a></p>
            {references.render(guide["references"])}
            {desk}
            <nav class="learn-neighbors">{neighbor(i - 1, "← 上一篇")}{neighbor(i + 1, "下一篇 →")}</nav>
            {film_related(guides, routes.get("cases"), key)}
          </div>
        </div>
      </article>"""
