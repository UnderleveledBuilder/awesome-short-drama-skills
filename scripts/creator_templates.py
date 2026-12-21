"""Script and shot-list worksheets, with independently sourced reading notes."""
from __future__ import annotations

import csv
from html import escape as e

from locales import LANGS

PATH = "/templates/vertical-drama-script/"
ACADEMY = "https://www.oscars.org/sites/oscars/files/complete_screen_writing_activities_guide.pdf#page=6"
FORMAT = "https://www.oscars.org/nicholl/screenwriting-resources"
FILM = "https://www.bilibili.com/video/BV1bKnw6zEsV/"

# Keep the established download URL. The notes summarize the Academy's
# excerpt, so the download also needs its own attribution and source.
EPISODE = f"""《心灵捕手》剧本读法
美国电影艺术与科学学院编剧教材 · 活动 2
以下是对教材节选的概述，台词只记大意。

场景
内景，肖恩的办公室，白天。

动作
肖恩坐在桌后。威尔端详墙上的画，画里一艘旧帆船正遇上暴风雨。

对白
威尔问画是不是肖恩画的。肖恩答了，反问威尔画不画画。

读法
先写威尔在看什么，再让他发问。哪怕第一句不点出帆船，观众也知道他指什么。

{ACADEMY}"""

BLANK = """《片名》 第 [集数] 集
人物：[姓名、身份、与对方的关系]

1-1　[内或外]　[日或夜]　[地点]

△ [人物正在做什么？]

[人物名]：[台词]

【屏幕文字】[观众必须看清的字]

1-2　[内或外]　[日或夜]　[地点]

△ [另一人的反应]

[人物名]：[台词]

【音效】[画面内外的声音]"""

# The source intervals are viewing windows, not consecutive edit decisions.
# Both the browser timer and the download derive their lengths from these.
HEADERS = ("片段", "场景", "原片开始", "原片结束", "时长（秒）", "焦点变化", "画面与动作", "分镜写法")
WINDOWS = (
    ("雪地", 118, 148, "前景两人转向石栏后方",
     "石栏后的马尔芙变清晰，哈利随后抬头。", "在两张前景侧脸之间留出石栏的位置。约 02:04 后景先清楚，下一镜才让哈利抬头。"),
    ("片尾", 265, 283, "眼镜转向人群",
     "哈利的眼镜变虚，马尔芙在人群里抬眼。", "约 04:27 先让哈利抬眼，约 04:31 再把焦点移到人群。旁人的说话声同时减弱。"),
)
SOURCE = "弗曳哥 · 第三集 · 看片区间，非逐镜切点"
SHOT_HEADERS = ("镜号", "场次", "起始秒", "结束秒", "时长（秒）", "景别与机位", "画面与动作", "对白与声音")


def rows():
    def clock(seconds):
        return f"{seconds // 60:02}:{seconds % 60:02}"

    for number, (scene, start, end, focus, picture, tip) in enumerate(WINDOWS, 1):
        yield (str(number), scene, clock(start), clock(end), str(end - start), focus, picture, tip)


def _copy(target, label):
    return (f'<button type="button" class="btn" data-script-copy="{target}" hidden '
            f'data-i18n-done="已复制" data-i18n-manual="已选中文本，请手动复制">{label}</button>')


def pages(site):
    columns = "".join(f'<th scope="col">{e(title)}</th>' for title in HEADERS)
    cuts = []
    for row in rows():
        cells = "".join(f'<td><span aria-hidden="true">{e(name)}</span>{e(value)}</td>'
                        for name, value in zip(HEADERS[1:], row[1:]))
        cuts.append(f'<tr><th scope="row">{row[0]}</th>{cells}</tr>')
    title = "竖屏短剧剧本模板"
    body = f"""<article class="episode-kit">
      <header>
        {site.h1("zh", title)}
        <p class="lead">从《心灵捕手》看动作怎么接台词，再看弗曳哥怎样用两次转焦拍出两个人的关系。</p>
        <nav class="episode-jumps">
          <a class="btn primary" href="script-template.txt" download>下载空白剧本 TXT</a>
          <a class="btn" href="shot-template.csv" download>空白分镜 CSV</a>
          <a href="#episode">读剧本节选分析</a>
          <a href="#blank">复制模板</a>
          <a href="#storyboard">看转焦分析</a>
        </nav>
      </header>
      <div class="episode-sheets">
        <section id="episode" aria-labelledby="episode-label">
          <h2 id="episode-label">先有动作，再有对白</h2>
          <div class="episode-actions">
            {_copy("episode-text", "复制笔记")}
            <a href="episode-01.txt" download>下载读稿笔记 TXT</a>
            <a href="{ACADEMY}">读学院教材里的原文</a>
          </div>
          <pre id="episode-text">{e(EPISODE)}</pre>
        </section>
        <section id="blank" aria-labelledby="blank-label">
          <h2 id="blank-label">空白模板</h2>
          <div class="episode-actions">
            {_copy("blank-text", "复制模板")}
            <a href="script-template.txt" download>下载模板 TXT</a>
          </div>
          <pre id="blank-text">{e(BLANK)}</pre>
          <p>替换方括号里的内容，动作只写镜头拍得到的事。场号和三角号方便短剧拍摄时对表，交稿时按收稿方要求调整。</p>
          <a href="/guides/vertical-drama-script-format/">查看场次、动作和台词的格式</a> · <a href="/guides/vertical-drama-script-format/#write">带稿创作</a>
        </section>
      </div>
      <section id="storyboard" aria-labelledby="board-label">
        <h2 id="board-label">弗曳哥第三集的两次转焦</h2>
        <p>雪地里，观众比哈利先看到马尔芙。片尾，观众跟着他的视线找到她。两次都是近处变模糊、远处变清晰，谁先看到她却变了。</p>
        <p>填分镜表时，先写谁最清楚，再写哪一个动作引出下一张清楚的脸。让观众先发现，用背景转清带出反应。跟着人物找人，把他的目光放在转焦前。切到下一镜才换行，同一镜内的焦点变化写在动作栏。</p>
        <p class="sub">{SOURCE}</p>
        <div class="episode-actions">
          <a class="btn" href="shot-template.csv" download>空白分镜 CSV</a>
          <a href="shot-list.csv" download>下载看片笔记 CSV</a>
          <a href="/tools/shot-duration/?example=episode">把两段时长带入计算器</a>
          <a href="/watch/foyege/#compare">读两次转焦的剪辑方法</a>
        </div>
        <table aria-labelledby="board-label">
          <thead><tr>{columns}</tr></thead>
          <tbody>{''.join(cuts)}</tbody>
        </table>
        <p class="sub">两段共 48 秒，省略中间剧情。表中记录的是成片里能看到的变化，未取得作者的分镜稿或生成指令。</p>
      </section>
      <section aria-labelledby="sources">
        <h2 id="sources">参考资料</h2>
        <ul>
          <li><a href="{ACADEMY}">美国电影艺术与科学学院 · 《心灵捕手》剧本节选</a>
            <p>教材第 6 页右栏有办公室一场的场景标题、动作和对白。教材对原剧本做过删节。</p></li>
          <li><a href="{FORMAT}">美国电影艺术与科学学院 · Nicholl 剧本格式指南</a>
            <p>投稿剧本通常省略场号和机位。这里的空白表是短剧制作时用的工作稿。</p></li>
          <li><a href="{FILM}">弗曳哥 · 《大难不死的男孩爱上纯血家族的女孩》第三集</a>
            <p>按哔哩哔哩播放器的分秒复看雪地和片尾。两次视线的含义是本站解读。</p></li>
        </ul>
      </section>
    </article>"""
    site.page("zh", PATH, title="竖屏短剧剧本模板下载｜空白剧本、分镜表和原片分析",
              description="下载可编辑的剧本 TXT 和分镜 CSV。读美国电影艺术与科学学院收录的《心灵捕手》节选分析，跟着弗曳哥第三集的两次转焦安排画面。",
              body=body, crumbs=[("教程", "/guides/"), (title, PATH)], lastmod="2026-12-21", wide=True)


def _safe(value):
    # Treat spreadsheet-ready text as data, even if a translation starts with a formula.
    if value.lstrip(" \t\r\n\ufeff").startswith(("=", "+", "-", "@", "＝", "＋", "－", "＠")):
        return "'" + value
    return value


def files(site):
    for lang, spec in LANGS.items():
        folder = site.dist / (spec["prefix"] + PATH).lstrip("/")

        def translate(text):
            return site.catalog.translate(text, lang=lang, path=PATH)

        # The blank CSV headers have no corresponding HTML table.
        headers = [_safe(translate(cell)) for cell in SHOT_HEADERS]
        if site.extract:
            continue
        for filename, source in (("episode-01.txt", EPISODE), ("script-template.txt", BLANK)):
            text = "\n".join(translate(line) for line in source.splitlines()) + "\n"
            (folder / filename).write_text(text, encoding="utf-8")
        with (folder / "shot-list.csv").open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow([_safe(translate(cell)) for cell in (*HEADERS, SOURCE)])
            for row in rows():
                writer.writerow([_safe(translate(cell)) for cell in row] + [FILM])
        with (folder / "shot-template.csv").open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(headers)
            for number in range(1, 13):
                writer.writerow([number] + [""] * (len(SHOT_HEADERS) - 1))
