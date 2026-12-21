"""A standalone article with optional, time-coded primary sources."""
from pathlib import Path
from creator_library import WATCH

# fragment, YouTube ID, Bilibili ID (same lesson), start in seconds, topic, what to look for, guide anchor
LESSON = "NZog-5vbTTA", "BV1NnhP6PEaR"
EPISODE = "m7EcEne_d8Y", "BV1bKnw6zEsV"
CHAPTERS = (
    ("skin", *LESSON, 173, "写实皮肤怎么写？", "写实皮肤课 · 01:53 起讲肤质，02:53 展示人像提示。", "image-prompt"),
    ("panel", *LESSON, 184, "人像面板用什么参数？", "写实皮肤课 · 01:15 底图分辨率更正，03:04 起为人像调节。", "watch"),
    ("faces", *LESSON, 228, "转脸前要准备哪些图？", "写实皮肤课 · 角色库与参考图，04:10 起按景别取舍细节。", "references"),
    ("turn", *LESSON, 290, "车窗边的五秒转脸", "写实皮肤课 · 04:40 动作设计，04:50 视频面板。", "motion"),
    ("blocking", "c1wWFrcy8wQ", "", 105, "换机位，怎样保证人没换位置？", "群像控场进阶 · 00:08 两版对照，01:45 空间关系，03:20 过肩镜头。", "camera-move"),
    ("film", *EPISODE, 118, "第三集 · 雪地邀舞", "第三集 · 01:58–02:28，石栏后的马尔芙先于哈利的反应进入焦点。", "snow"),
    ("compare", *EPISODE, 265, "第三集 · 人群里的马尔芙", "第三集 · 04:25–04:43，视线先动，焦点从眼镜移向人群。", "snow"),
    ("ball", "Waim1H0GR_A", "BV1kZHK6VEgZ", 100, "舞会预告 · 先给手，再露脸", "舞会预告 · 01:40–01:55，手套、切黑与道歉之间的停顿。", "ball"),
)


def entry(row):
    key, video, bili, start, name, note, anchor = row
    stamp = f'{start // 60:02d}:{start % 60:02d}'
    b = f'<a href="https://www.bilibili.com/video/{bili}/?t={start}">B 站 ↗</a>' if bili else ""
    return f"""<li id="source-{key}" data-video="{video}" data-start="{start}">
      <div class="watch-row"><span translate="no">{stamp}</span><h4>{name}</h4></div>
      <p>{note}</p>
      <nav><button type="button" hidden>播放出处</button>{b}
        <a href="https://www.youtube.com/watch?v={video}&amp;t={start}s">YouTube ↗</a>
        <a href="/guides/foyege-ai-film/#{anchor}">完整案例</a></nav></li>"""


def pages(site):
    from build_site import BASE
    title = "弗曳哥的 AI 视频制作方法：写实皮肤、转脸与多人站位"
    description = "从人物底图到五秒车窗转脸，拆开生图参数、肤质提示词和逐秒动作。再用弗曳哥的群像教学与原片讲清换机位、转焦和悬念剪辑。"
    methods = (Path(__file__).resolve().parents[1] / "web/learn/foyege.html").read_text(encoding="utf-8")
    body = f"""<article class="watch-index">
      <header><a href="/guides/foyege-ai-film/">↑ 案例目录</a>{site.h1("zh", title)}
        <p class="lead">先做一张经得起放大的脸，再写五秒里眼睛、头和光各怎么动。下面用弗曳哥的车窗镜头讲生成，用雪地邀舞和舞会预告讲剪辑。</p>
      </header>
      {methods}
      <section id="sources">
        <h2>参考资料</h2>
        <p>弗曳哥公开的教程和原片。文中的提示词由本站按演示改写，排错建议和成片分析由本站整理。面板参数仅对应教学演示。</p>
        <div class="watch-grid">
          <div class="watch-view" hidden>
            <iframe title="弗曳哥本人教学与原片" allow="autoplay; encrypted-media; picture-in-picture; fullscreen"
              referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe>
            <strong role="status"></strong>
          </div>
          <div class="watch-list">
            <h3>本人教学</h3><ol>{''.join(map(entry, CHAPTERS[:5]))}</ol>
            <h3>成片观察</h3><ol>{''.join(map(entry, CHAPTERS[5:]))}</ol>
          </div>
        </div>
        <p><cite translate="no">即梦 · Seed3D 3.0 与多模型实战 · 用截图做分镜，用录屏参考运镜</cite></p>
        <p>这段演示了在视频生成的全能参考里输入 @，从列表选中素材并写明用途。</p>
        <p><a href="https://space.bilibili.com/1383971575">弗曳哥 · B 站主页 ↗</a>　<a href="https://www.youtube.com/@Fo_yege1664">Foyege · YouTube ↗</a></p>
      </section></article>"""
    site.page("zh", WATCH, title=title, description=description, body=body,
              crumbs=[("教程", "/guides/"), (title, WATCH)], wide=True, lastmod="2026-12-21",
              jsonld=[{"@context": "https://schema.org", "@type": "Article", "headline": title,
                       "description": description, "mainEntityOfPage": BASE + WATCH, "url": BASE + WATCH,
                       "dateModified": "2026-12-21", "inLanguage": "zh-CN",
                       "citation": [{"@type": "CreativeWork", "url": "https://www.youtube.com/watch?v=" + vid}
                                    for vid in dict.fromkeys(row[1] for row in CHAPTERS)]}])
