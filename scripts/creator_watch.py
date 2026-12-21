"""Time-coded links to the creator's own uploads. Never imply ownership of his work."""
from creator_library import WATCH

# fragment, YouTube ID, Bilibili ID (same lesson), start in seconds, topic, what to look for, guide anchor
LESSON = "NZog-5vbTTA", "BV1NnhP6PEaR"
EPISODE = "m7EcEne_d8Y", "BV1bKnw6zEsV"
CHAPTERS = (
    ("skin", *LESSON, 173, "写实皮肤怎么写？", "看脸颊、眼下和鼻尖怎样分区描述。", "image-prompt"),
    ("panel", *LESSON, 184, "人像面板用什么参数？", "暂停对照模型和设置，分清生图与生视频。", "watch"),
    ("faces", *LESSON, 228, "转脸前要准备哪些图？", "看同一个人的正面、侧面、背面和表情。", "references"),
    ("turn", *LESSON, 290, "车窗边的五秒转脸", "先看全能参考、720P、5 秒，再看光怎样从脸上移过。", "motion"),
    ("blocking", "c1wWFrcy8wQ", "", 105, "换机位，怎样保证人没换位置？", "盯住蓝西服和绿椅，分清画面左右与房间方位。", "camera-move"),
    ("film", *EPISODE, 118, "第三集 · 雪地邀舞", "两张脸变虚，石栏后的人变清楚。观众比哈利先看到了谁？", "snow"),
    ("compare", *EPISODE, 265, "第三集 · 人群里的马尔芙", "再看焦点怎样从眼镜移到人群里的马尔芙。两次转焦，寻找对方的人换了。", "snow"),
    ("ball", "Waim1H0GR_A", "BV1kZHK6VEgZ", 100, "舞会预告 · 先给手，再露脸", "注意手套、重响、切黑和道歉出现的先后顺序。", "ball"),
)


def entry(row):
    key, video, bili, start, name, note, anchor = row
    stamp = f'{start // 60:02d}:{start % 60:02d}'
    b = f'<a href="https://www.bilibili.com/video/{bili}/?t={start}">B 站 ↗</a>' if bili else ""
    return f"""<li id="{key}" data-video="{video}" data-start="{start}">
      <div class="watch-row"><span translate="no">{stamp}</span><h3>{name}</h3></div>
      <p>{note}</p>
      <nav><button type="button" hidden>在这里看</button>{b}
        <a href="https://www.youtube.com/watch?v={video}&amp;t={start}s">YouTube ↗</a>
        <a href="/guides/foyege-ai-film/#{anchor}">看拆解</a></nav></li>"""


def pages(site):
    from build_site import BASE
    title = "弗曳哥本人教学与原片"
    description = "从写实皮肤到五秒转脸，直接看弗曳哥的视频面板。对照第三集两次转焦和舞会预告，按时间点跳到作者原片。"
    body = f"""<article class="watch-index">
      {site.h1("zh", title)}
      <nav class="watch-jump"><a href="#skin">写实皮肤</a><a href="#turn">五秒转脸</a><a href="#blocking">多人站位</a><a href="#film">第三集</a><a href="#ball">舞会预告</a></nav>
      <div class="watch-grid">
        <div class="watch-view">
          <iframe title="弗曳哥本人教学与原片" src="https://www.youtube-nocookie.com/embed/{LESSON[0]}?start=173&amp;playsinline=1"
            allow="autoplay; encrypted-media; picture-in-picture; fullscreen" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe>
          <strong role="status"></strong>
          <p>播放器打不开？用每段下面的链接直接看作者原视频。</p>
          <a href="/guides/foyege-ai-film/#texture">看参数与提示词模板 →</a>
        </div>
        <div class="watch-list">
          <h2>本人教学</h2><ol>{''.join(map(entry, CHAPTERS[:5]))}</ol>
          <h2>成片观察</h2><ol>{''.join(map(entry, CHAPTERS[5:]))}</ol>
        </div>
      </div>
      <section id="sources"><h2>参考资料</h2>
        <p>原视频由弗曳哥发布。上面按教学演示与成片分列，成片的镜头解读由本站整理。</p>
        <p><a href="https://space.bilibili.com/1383971575">弗曳哥 · B 站主页 ↗</a>　<a href="https://www.youtube.com/@Fo_yege1664">Foyege · YouTube ↗</a></p>
      </section></article>"""
    site.page("zh", WATCH, title=title, description=description, body=body,
              crumbs=[("教程", "/guides/"), (title, WATCH)], wide=True, lastmod="2026-12-21",
              jsonld=[{"@context": "https://schema.org", "@type": "CollectionPage", "name": title,
                       "url": BASE + WATCH, "inLanguage": "zh-CN",
                       "hasPart": [{"@type": "CreativeWork", "url": "https://www.youtube.com/watch?v=" + vid}
                                   for vid in dict.fromkeys(row[1] for row in CHAPTERS)]}])
