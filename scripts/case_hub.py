"""One case, two reading orders. Forward and return links share the same shot list."""
from html import escape as esc
import csv
import json
from pathlib import Path
import re

from creator_templates import _safe
from locales import LANGS

from case_scenes import SCENES
from process_tree import FILM, PROCESS

HOME = f"/guides/{FILM}/"
# Keep every original chapter URL. The final close reading is optional.
CHAPTERS = ("story", "practice", "blocking", "texture", "assets", "generate", "editing", "delivery", "analysis")

# Camera and editing diagrams. No frame grabs or reenactments.
DIAGRAMS = {
    "turn": ('<path d="M10 23Q32 1 54 23Q32 45 10 23Z"/><circle cx="28" cy="23" r="9"/>'
             '<path class="accent" d="M28 23h20m-6-5 6 5-6 5M10 42h44"/>'),
    "casting": ('<path d="M12 17V7h11m18 0h11v10M12 31v10h11m18 0h11V31"/>'
                '<ellipse cx="32" cy="22" rx="12" ry="16"/><path class="accent" d="M14 19h36M21 30h22"/>'),
    "snow": ('<circle cx="8" cy="31" r="12"/><circle cx="56" cy="31" r="12"/>'
             '<circle cx="32" cy="16" r="5"/><path class="accent" d="M22 14V6h7m6 0h7v8m0 4v8h-7m-6 0h-7v-8"/>'),
    "blocking": ('<path d="M18 18h28v12H18z"/><path class="accent" d="M53 10Q68 33 46 43m3-7-3 7 8 1"/>'
                 + ''.join(f'<circle cx="{x}" cy="{y}" r="3.5"/>' for x, y in
                           ((10, 24), (24, 10), (40, 10), (24, 38), (40, 38), (54, 24)))),
    "ball": ('<path d="M5 15h17v18H5zm37 0h17v18H42zM5 39h17m20 0h17"/>'
             '<path class="accent" d="M32 6v35M27 6h10"/>'),
}


def diagram(key):
    return (f'<span class="case-diagram" translate="no"><svg aria-hidden="true" viewBox="0 0 64 48" '
            f'fill="none" stroke="currentColor" stroke-width="1.6">{DIAGRAMS[key]}</svg></span>')


COVERS = {HOME: "foyege", "/guides/ancestra-ai-film/": "ancestra", "/guides/air-head-ai-film/": "air-head"}


def share(target="", label=None):
    label = label or ("分享这一节" if target else "分享完整案例")
    return (f'<button class="case-share" data-share="{target}" type="button" hidden '
            f'data-i18n-ok="链接已复制" data-i18n-failed="请手动复制" aria-live="polite">{label}</button>')


def actions(key):
    return f'<div class="case-actions"><a href="#overview">↑ 案例目录</a>{share()}{share(key)}</div>'


# Bind an evidence link by the published work, never by list position.
SOURCES = {
    "turn": "NZog-5vbTTA",
    "casting": "newrank.cn/article/detail/34841",
    "snow": "BV1bKnw6zEsV",
    "blocking": "c1wWFrcy8wQ",
    "ball": "Foyege24/status/2113944213499097218",
}


def evidence(records):
    anchors = {}
    for key, *_ in SCENES:
        match, = (r["url"] for r in records if SOURCES[key] in r.get("url", ""))
        anchors[match] = "evidence-" + key
    budget, = (r["url"] for r in records if "original.ifeng.com/" in r.get("url", ""))
    anchors[budget] = "evidence-budget"
    return anchors


DIRECTIONS = {
    "turn": ("视频提示词 · 按秒转脸",),
    "casting": ("生图提示词 · 两种表情分开出图",),
    "snow": ("分镜一 · 观众先看见", "分镜二 · 跟着目光看"),
    "blocking": ("视频提示词 · 先绑定六人参考图",),
    "ball": ("剪辑与音效表 · 按顺序剪接",),
}


CUES = json.loads((Path(__file__).resolve().parents[1] / "web/learn/ball-cues.json").read_text(encoding="utf-8"))


def board():
    # The browser and the spreadsheet share the same rows, in the same order.
    columns = "".join(f'<th scope="col">{esc(text)}</th>' for text in CUES[0])
    rows = ""
    for time, *details in CUES[1:]:
        cells = "".join(f'<td data-i18n-field="{esc(label)}">{esc(text)}</td>'
                        for label, text in zip(CUES[0][1:], details, strict=True))
        rows += f'<tr><th scope="row">{time}</th>{cells}</tr>'
    return f"""<h3 id="ball-board">舞会邀约的十五秒分镜表</h3>
      <p>按作者在 X 发布的预告计时，时间取整。每行记录动作或声音的变化，同一个镜头可以占几行。最后一列为本站建议。</p>
      <div class="case-actions"><a href="ball-cues.csv" download>下载分镜表 CSV</a>
        <a href="#evidence-ball">核对原片</a></div>
      <table class="ball-cues" aria-labelledby="ball-board"><thead><tr>{columns}</tr></thead>
      <tbody>{rows}</tbody></table>{create()}"""


def files(site):
    if site.extract:
        return
    for lang, locale in LANGS.items():
        folder = site.dist / (locale["prefix"] + HOME).lstrip("/")
        with (folder / "ball-cues.csv").open("w", encoding="utf-8-sig", newline="") as handle:
            writer = csv.writer(handle)
            for row in CUES:
                writer.writerow([_safe(site.catalog.translate(cell, lang, HOME)) for cell in row])


def shot(scene, copy_button):
    key, title, cue, method, prompt, fix, links = scene
    blocks = []
    instructions = (prompt,) if isinstance(prompt, str) else prompt
    for i, (heading, text) in enumerate(zip(DIRECTIONS[key], instructions, strict=True)):
        target = "directions-" + key + (f"-{i+1}" if i else "")
        blocks.append(f'<div class="case-actions"><strong>{heading}</strong>{copy_button(target)}</div>'
                      f'<p id="{target}" class="case-instruction">{esc(text)}</p>')
    short = ('<p>先用精简版试转头，动作自然后再按秒安排。 <a href="#beat">视频提示词</a></p>'
             if key == "turn" else "")
    if key == "ball":
        short = '<p><a href="#ball-board">看十五秒分镜表并下载</a></p>'
    steps = ''.join(f'<li><a href="{link}">{esc(name)}</a></li>' for name, link in links)
    return f"""<details class="case-shot" id="scene-{key}">
      <summary>{diagram(key)}<span><b>{esc(title)}</b><small>{esc(cue)}</small></span></summary>
      <div class="case-method">
        <p>{esc(method)}</p>
        {short}<small>本站根据原作整理</small>
        {"".join(blocks)}
        <p><b>出错时</b>　{esc(fix)}</p>
        <ol>{steps}</ol>
        <div class="case-actions"><a href="#evidence-{key}">参考资料</a>{share("scene-" + key, "分享这个镜头")}</div>
      </div>
    </details>"""


def overview(copy_button, skin_id):
    steps = ''.join(f'<a href="#{key}"><span>{i:02}</span><b>{label}</b><small>{goal}</small></a>'
                    for i, (key, (label, goal, _)) in enumerate(zip(CHAPTERS[:-1], PROCESS, strict=True), 1))
    by_id = {row[0]: shot(row, copy_button) for row in SCENES}
    originals = by_id["ball"] + by_id["snow"] + by_id["casting"]
    demos = by_id["turn"] + by_id["blocking"]
    return f"""<div class="case-facts">
      <a href="#generate"><small>视频模型</small><b>Seedance 2.5</b></a>
      <a href="#budget"><small>每集积分折合人民币</small><b>约 500–1,600 元</b></a>
      <a href="#evidence-budget"><small>早期最快用时</small><b>约一周一集</b></a>
      </div>
      <div class="case-notes"><a href="#evidence-budget">据作者 2026 年 11 月自述</a></div>
      <nav class="case-fast">
      <a href="#ball-board">舞会分镜表</a><a href="#texture">电影质感</a><a href="#casting">角色设计</a>
      <a href="#lookup">提示词与参数</a><a href="#workflow">制作流程</a>
      <a href="#sources">参考资料</a>{copy_button(skin_id, "复制肤质提示词")}
      </nav>
      <div class="case-map">
        <section id="shots"><h2>原片镜头</h2>{originals}
        <h2>作者另拍的教学示范</h2>{demos}</section>
        <section id="workflow"><h2>按制作流程查</h2>
          <nav>{steps}<a href="#analysis"><span>+</span><b>原片拆解</b><small>两次转焦的区别</small></a></nav>
        </section>
      </div>
      <nav id="lookup" class="case-quick">
        <b>提示词与参数</b>
        <a href="#image-prompt">生图提示词</a><a href="#beat">视频提示词</a>
        <a href="#models">模型参数</a><a href="#casting">角色设计</a>
        <a href="#quality-check">检查换脸</a><a href="/watch/foyege/#methods">按画面问题查</a>
        <a href="#more-cases">其他案例</a><a href="#write">用我的故事创作</a>
      </nav>
      <nav class="case-guides">
        <a href="/guides/cinematic-ai-video/">怎样消除蜡像感</a>
        <a href="/guides/continuous-ai-video/">几秒素材怎么连成一分钟</a>
        <a href="/guides/ai-film-budget/">一个人拍片的预算</a>
      </nav>"""


def create():
    return """<nav class="case-create">
        <b>磨戏场 · 用自己的故事创作</b>
        <a href="#idea">用我的点子写一场戏 →</a>
        <a href="#draft">把我的剧本拆成分镜 →</a></nav>"""


def returns(path):
    """Each outbound link has a matching, language-local return route in static HTML."""
    routes = {}
    for key, title, *_, links in SCENES:
        for i, (_, url) in enumerate(links):
            dest, _, fragment = url.partition("#")
            if (dest or HOME) != path:
                continue
            next_link = ""
            if i + 1 < len(links):
                label, to = links[i+1]
                to = HOME + to if to.startswith("#") else to
                next_link = f'<a class="case-next" href="{to}">{esc(label)} →</a>'
            if fragment in routes:
                raise ValueError(f"Ambiguous case return for {url}")
            routes[fragment] = (f'<nav class="case-trail" data-for="{fragment}">'
                                f'<a href="{HOME}#scene-{key}">← {esc(title)}</a>'
                                f'<span translate="no">{i + 1}/{len(links)}</span>{next_link}</nav>')
    return routes


def connections(path, body):
    # A section can be a heading, a rendered quick answer, or a whole tool section.
    # Mark only the original content. IDs are checked again against every final locale.
    links = returns(path)
    # From the original in-depth article, this worked example is also reached
    # directly, independently of the input setup chapter in the shot itinerary.
    if path == "/guides/seedance-image-to-video/":
        body = re.sub(r'(<h2 id="shoot">.*?</h2>\s*<p>.*?</p>)',
                      lambda m: m[0] + f'<nav class="case-trail"><a href="{HOME}#scene-turn">← {esc(next(row[1] for row in SCENES if row[0] == "turn"))}</a>'
                      f'<a class="case-next" href="{HOME}#first-take">对照三帧查换脸 →</a></nav>', body, flags=re.S)
    if not links:
        return body
    def bridge(match):
        key = match["key"]
        return match[0] + links.pop(key, "")
    body = re.sub(r'<(?:h[23]|section|div)\b[^>]* id="(?P<key>[\w-]+)"[^>]*>(?:[^<]*</h[23]>)?', bridge, body)
    if links:
        raise ValueError(f"{path}: missing shot steps {list(links)}")
    return body
