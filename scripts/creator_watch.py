"""A watch page for the site's original film, with the matching edit and source takes."""
from html import escape
from pathlib import Path
import re

import workshops
from locales import LANGS

URL = "/watch/rehearsal/"
WEB = Path(__file__).resolve().parents[1] / "web"
POSTER = "/static/previews/rehearsal-1-960.webp"
MOVIE = "/static/rehearsal.mp4"

# Record in/out, source in/out (seconds). Out points are exclusive, all at 24 fps.
CUTS = (
    (0, 3, 0, 2.25, "两人同框", "画面放慢到 0.75 倍。男生的尾音留到成片约 3.4 秒，让观众看见通知时还听得见他。"),
    (3, 5, 0, 2, "录取通知", "原片的手机上没有字。剪辑时把通知加在屏幕中央，雨声循环铺满 15 秒。"),
    (5, 9, 0, 4, "她收住笑", "第 7 秒她还看着手机笑，到 8.5 秒已经望向右边。先笑再抬眼，观众才知道她为什么笑。"),
    (9, 12, 0, 3.75, "扣下手机", "加速到 1.25 倍，保留手机碰桌的声音。手刚碰到伞就切镜。"),
    (12, 15, 1.5, 5.5, "他接过伞", "跳过开头手没动的部分。把这 4 秒压到 3 秒，留下他握住伞柄、她松手的动作。"),
)


def _links():
    return "".join(
        f'<a href="{URL}?t={start}" data-seek="{start}"><span>00:{start:02d}</span>{title}</a>'
        for start, _, _, _, title, _ in CUTS
    )


def _rushes():
    items = []
    for i, (start, end, src_in, src_out, title, notes) in enumerate(CUTS, 1):
        asset = f"/static/rehearsal-{i}"
        # Show exactly what was sent to the generator. Preserve punctuation, line breaks
        # and the Chinese line spoken in shot 1 across translated pages.
        instructions = (WEB / f"static/rehearsal-{i}.txt").read_text(encoding="utf-8")
        video = instructions.split("\nVIDEO\n")[1].split("\n\n", 1)[1].strip()
        items.append(f"""<article class="cut-row" id="shot-{i}"
          data-start="{start}" data-end="{end}" data-in="{src_in}" data-out="{src_out}">
          <img src="{asset}.png" width="1672" height="941" loading="lazy" alt="{title}">
          <div>
            <h3><a href="{URL}?t={start}" data-seek="{start}">00:{start:02d}–00:{end:02d}</a> <b>{title}</b></h3>
            <p><span>原片取段</span> <samp>{src_in}–{src_out} s</samp> · {notes}</p>
            <nav><a href="{asset}.png" download>首帧 PNG</a>
              <a href="{asset}.mp4" download>原片 MP4</a>
              <a href="{asset}.txt" download>生图和视频指令 TXT</a></nav>
            <details><summary>查看视频提示词原文</summary>{_prompt(video)}</details>
          </div>
        </article>""")
    return "".join(items)


def _prompt(text):
    return f"""<div class="watch-prompt">
        <pre translate="no" lang="en">{escape(text)}</pre>
        <button class="btn" type="button" data-copy-shot hidden data-i18n-ok="已复制"
          data-i18n-failed="请手动复制">复制提示词</button></div>"""


def _lighting():
    guide = (WEB / "content/zh/guides__grok-image-to-video.html").read_text(encoding="utf-8")
    prompt = re.search(r'<pre data-render[^>]*>(.*?)</pre>', guide, re.S)[1]
    pair = workshops.takes()
    for name in ("drummer-night", "drummer-up"):
        pair = pair.replace(f'poster="/static/{name}.png"', f'poster="/static/previews/{name}-960.webp"')
    return f"""
      <section id="compare" class="watch-section">
        <h2>试光对照 · 加尾帧后，抬眼有多晚？</h2>
        <p>这两条都看向左窗。正片的第三镜要看右边的搭档，用了另一张首帧。</p>
        {pair}
        <p>两次都用 Grok 和同一条动作指令。A 只给首帧，生成 6 秒。B 加尾帧，生成 5 秒。模式、时长都变了，各只生成一次，不能把差异全归给尾帧。</p>
        <nav><a href="/static/drummer-night.png" download>共用首帧 PNG</a>
          <a href="/static/drummer-up.png" download>B 的尾帧 PNG</a>
          <a href="/guides/grok-image-to-video/#start">查看输入参数</a></nav>
        {_prompt(prompt)}
      </section>
      <section id="skin" class="watch-section">
        <h2>皮肤像塑料？先看鼻影和眼下</h2>
        <div class="watch-skin">
          <figure><img loading="lazy" width="1672" height="941" src="/static/drummer-flat.png"
              alt="正面补光把脸颊和鼻翼提亮，阴影很浅">
            <figcaption><a href="/static/drummer-flat.png" download>正面补光 · 下载原图</a></figcaption></figure>
          <figure><img loading="lazy" width="1672" height="941" src="/static/drummer-night.png"
              alt="左窗冷光沿脸颊渐暗，发梢有一点暖光">
            <figcaption><a href="/static/drummer-night.png" download>侧窗光 · 下载原图</a></figcaption></figure>
        </div>
        <p>把主光移到左窗，右后方暖灯只擦过发梢。把反光限定在鼻尖和下唇，眼下留浅纹，鼻翼保留细小、不均匀的纹理。</p>
        <nav><a href="/static/drummer-night.txt" download>下载窗光生图原文</a>
          <a href="/guides/foyege-ai-film/#image-prompt">看完整布光提示词</a></nav>
      </section>"""


def pages(site):
    from build_site import BASE, publisher
    title = "《雨夜排练厅》15 秒 AI 短片与五镜剪辑表"
    description = "两名乐手争一个巡演名额。看完 15 秒短片，按时间点下载五条 Grok 原片、首帧和生成指令，再对照剪辑表还原每个切点。"
    tracks = "".join(
        f'<track kind="subtitles" srclang="{item["hreflang"]}" label="{escape(item["name"])}"'
        f' src="/static/rehearsal-{code}.vtt">'
        for code, item in LANGS.items() if code != "zh"
    )
    body = f"""<article class="watch-film">
      <header>{site.h1("zh", "雨夜排练厅")}<span>原创 AI 短片 · 15 秒</span></header>
      <section id="film">
        <div class="watch-screen">
          <div class="rehearsal"><video controls playsinline preload="none" width="1280" height="720"
            aria-label="雨夜排练厅" poster="{POSTER}" src="{MOVIE}">{tracks}</video></div>
          <nav id="cuts" aria-label="按镜头播放">{_links()}</nav>
        </div>
        <p role="status" hidden data-watch-error>暂时无法定位，请拖动播放条或下载成片。</p>
        <div class="watch-intro"><p>两个人争一个巡演名额。男生说自己没选上，女生的手机亮了。</p>
          <a class="btn primary" href="{MOVIE}" download>下载成片 MP4</a></div>
        <nav class="watch-index"><a href="#rushes">五镜素材和剪辑表</a>
          <a href="#compare">首帧与首尾帧对照</a><a href="#skin">皮肤质感对比</a></nav>
      </section>
      <section class="watch-section" id="rushes">
        <div class="watch-heading"><h2>五镜剪辑表</h2>
          <button type="button" class="btn" data-cut-sheet hidden>下载剪辑表 CSV</button>
        </div>
        <p>本站用 Grok 为每张首帧生成一条 6 秒原片，剪成每秒 24 帧的短片。先用<a href="/static/drummer-portrait.png" download>同一张定妆照</a>做第一、三镜，再用第一镜的首帧做第二、四、五镜。</p>
        {_rushes()}
        <p>手机在特写里的角度和双人镜略有出入。补拍时可以从双人镜的最后一帧裁出手机，再做特写。</p>
        <nav><a href="/tools/shot-duration/">计算自己的分镜时长</a>
          <a href="/guides/foyege-ai-film/#rushes">看原片与成片的剪法</a></nav>
      </section>
      {_lighting()}
      <section id="sources" class="watch-section">
        <h2>参考资料</h2>
        <p><a href="/about/" rel="author"><span translate="no">Awesome Short Drama Skills</span></a> · 本站原创短片，角色均为虚构。</p>
        <ul>
          <li><a href="#rushes">《雨夜排练厅》五条原片和输入记录</a> · 核对素材、台词和剪辑时间。</li>
          <li><a href="/guides/grok-image-to-video/#compare">本站 Grok CLI 1.0.77 两次试光记录</a> · 核对帧数、模式和原始指令。</li>
          <li><a href="/guides/foyege-ai-film/#skin">弗曳哥公开演示与时间点</a> · 了解肤质设置。上面的画面均为本站示例。</li>
        </ul>
      </section>
    </article>"""
    # First published in the main branch at 31b40ca. The watch route came later.
    # Google's Clip / SeekToAction minimum duration is 30s, so leave these five
    # playable deep links in the UI only for this 15s film.
    video = {
        "@context": "https://schema.org", "@type": "VideoObject",
        "name": title, "description": description, "contentUrl": BASE + MOVIE,
        "thumbnailUrl": BASE + POSTER, "url": BASE + URL,
        "duration": "PT15S", "uploadDate": "2026-12-20T18:24:02-07:00",
        "publisher": publisher(), "inLanguage": "zh-CN",
    }
    site.page("zh", URL, title=title, description=description, body=body,
              crumbs=[("教程", "/guides/"), ("雨夜排练厅", URL)], jsonld=[video],
              og_type="video.other", wide=True, lastmod="2026-12-21")
