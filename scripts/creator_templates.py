"""Printable script and shot list. Render and export the same localized lines."""
from __future__ import annotations

import csv
from html import escape as e

from locales import LANGS

PATH = "/templates/vertical-drama-script/"
EPISODE = """《门后的第三声》 第 1 集
人物：何满，外卖员。宋岚，704 室住户。

1-1　内　夜　七楼走廊

△ 何满左手拎着一袋面，右手举起手机，对了对门牌。

【订单备注】敲两下，等一秒，再敲一下。

△ 何满收起手机，照着敲。门猛地拉开一条缝。

宋岚：谁教你这么敲的？

何满：点面的人。您看。

△ 何满掏出手机，指给她看下单人的号码。

宋岚：这是我老公的号。

△ 她抬起头。

宋岚：他上周就死了。

1-2　内　夜　704 室玄关

△ 手机一震。

【新备注】钥匙在碗底。

△ 宋岚接过袋子，双手托起面碗。碗底粘着一把系红绳的铜钥匙。

宋岚：这根绳是我系的。下葬那天，我把它放进了他口袋。

△ 她身后，卧室里传来两下敲门声。隔了一秒，又一下。

1-3　内　夜　卧室门外

△ 宋岚放下面碗，扯下钥匙，奔向卧室。何满跟上。

△ 钥匙刚插进锁眼，何满的手机又震了一下。

【新备注】别开门。里面那个人杀了我。

何满：别开！

△ 咔哒。切黑。"""

BLANK = """《片名》 第 1 集
人物：[姓名、身份、与对方的关系]

1-1　[内或外]　[日或夜]　[地点]

△ [开场，人物正在做什么？]

[人物名]：[台词]

【屏幕文字】[观众必须看清的字]

1-2　[内或外]　[日或夜]　[地点]

△ [出现什么证据，让人物改变主意？]

[人物名]：[台词]

1-3　[内或外]　[日或夜]　[地点]

△ [人物做出选择，留下一个还没揭晓的结果]

【音效】[切黑前的最后一声]"""

# One cut list drives both the visible timing and the spreadsheet. The time
# estimates are editorial choices, not measurements of a generated video.
HEADERS = ("镜号", "场次", "起始秒", "结束秒", "时长（秒）", "景别与机位", "画面与动作", "对白与声音")
SHOTS = (
    (1, 4, "手部特写", "手机占下半屏，上方露出 704 门牌。", "屏显敲门的三步备注。"),
    (1, 4, "侧面近景", "何满把手机放进口袋，右手抬到门边。", "敲两下，停一秒，再敲一下。"),
    (1, 5, "门内反打", "门开一条缝，宋岚盯住何满的手。", "宋岚追问敲门暗号。"),
    (1, 5, "越肩近景", "从宋岚肩后拍何满亮出订单。", "何满请她看下单人的号码。"),
    (1, 6, "正面近景", "宋岚从屏幕抬眼看向何满。", "宋岚认出号码，停顿，说出死讯。"),
    (2, 4, "插入特写", "画面停在手机上的新备注。", "震动。屏显钥匙在碗底。"),
    (2, 6, "低机位特写", "宋岚接过袋子，托起面碗，红绳垂下来。", "塑料袋的窸窣声。"),
    (2, 6, "侧面近景", "宋岚用拇指拨动钥匙上的红绳。", "宋岚说出下葬当天的事。"),
    (2, 4, "固定中景", "宋岚回头，身后卧室的门紧闭。", "重复第 2 镜的三下敲门声。"),
    (3, 6, "背后跟拍", "宋岚搁碗、撕下钥匙，冲向卧室。何满跟上。", "胶带撕开，脚步声逼近。"),
    (3, 4, "极近特写", "钥匙插进锁眼，红绳绕在指间。", "金属摩擦，手机震动。"),
    (3, 6, "手机特写", "新备注占满画面。最后一秒切黑。", "读完警告后，何满喊停，门锁咔哒一响。"),
)


def rows():
    start = 0
    for number, (scene, seconds, framing, picture, sound) in enumerate(SHOTS, 1):
        end = start + seconds
        # A bare 1-2 becomes a calendar date in many spreadsheet imports.
        yield (str(number), f"S1-{scene}", str(start), str(end), str(seconds), framing, picture, sound)
        start = end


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
        <p class="lead">一碗面，两次敲门。点面的人已经死了七天。</p>
        <p class="sub">本站原创 · 60 秒 · 3 场 · 12 镜 · 9:16 竖屏</p>
        <nav class="episode-jumps">
          <a class="btn primary" href="script-template.txt" download>下载空白剧本 TXT</a>
          <a href="#episode">读完整剧本</a>
          <a href="#blank">复制模板</a>
          <a href="#storyboard">看分镜表</a>
        </nav>
      </header>
      <div class="episode-sheets">
        <section id="episode" aria-labelledby="episode-label">
          <h2 id="episode-label">第一集剧本</h2>
          <div class="episode-actions">
            {_copy("episode-text", "复制剧本")}
            <a href="episode-01.txt" download>下载范例 TXT</a>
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
          <p>替换方括号里的内容，动作只写镜头拍得到的事。手机上的字单独一行，留给后期叠加。</p>
          <a href="/guides/vertical-drama-script-format/">查看场次、动作和台词的格式</a> · <a href="/guides/vertical-drama-script-format/#write">带稿创作</a>
        </section>
      </div>
      <section id="storyboard" aria-labelledby="board-label">
        <h2 id="board-label">同一集的分镜表</h2>
        <p>第 2 镜和第 9 镜用同一段敲门声。第二次只拍宋岚回头，观众就能认出暗号。</p>
        <div class="episode-actions">
          <a class="btn" href="shot-list.csv" download>下载分镜 CSV</a>
          <a href="shot-template.csv" download>空白分镜 CSV</a>
          <a href="/tools/shot-duration/?example=episode">重新排镜头时长</a>
        </div>
        <table aria-labelledby="board-label">
          <thead><tr>{columns}</tr></thead>
          <tbody>{''.join(cuts)}</tbody>
        </table>
        <p class="sub">时间按秒估算，拍摄前用演员实读的台词长度调整。表格中的时间和镜头顺序都可编辑。</p>
      </section>
      <section aria-labelledby="sources">
        <h2 id="sources">参考资料</h2>
        <ul>
          <li><a href="/guides/vertical-drama-script-format/#part-1">本站 · 竖屏短剧剧本格式与示例</a>
            <p>沿用外卖员、订单备注和红绳钥匙的设定。本页另写了完整一集，敲门暗号和分镜均为原创。</p></li>
          <li><a href="/evals/round-1/">本站 · 第一轮剧本实测</a>
            <p>原稿可用来对照场次编号和动作标记的不同写法。这里选用其中一种排版，交稿时以收稿方要求为准。</p></li>
        </ul>
      </section>
    </article>"""
    site.page("zh", PATH, title="竖屏短剧剧本模板下载：60 秒完整范例与分镜表",
              description="读完一集原创悬疑短剧，对照 12 个镜头的景别、动作、声音与时长。免费复制剧本，下载空白 TXT 模板和 CSV 分镜表。",
              body=body, crumbs=[("教程", "/guides/"), (title, PATH)], lastmod="2026-12-21", wide=True)


def _safe(value):
    # Treat spreadsheet-ready text as data, even if a translation starts with a formula.
    if value.lstrip(" \t\r\n\ufeff").startswith(("=", "+", "-", "@", "＝", "＋", "－", "＠")):
        return "'" + value
    return value


def files(site):
    if site.extract:
        return
    for lang, spec in LANGS.items():
        folder = site.dist / (spec["prefix"] + PATH).lstrip("/")

        def translate(text):
            return site.catalog.translate(text, lang=lang, path=PATH)

        for filename, source in (("episode-01.txt", EPISODE), ("script-template.txt", BLANK)):
            text = "\n".join(translate(line) for line in source.splitlines()) + "\n"
            (folder / filename).write_text(text, encoding="utf-8")
        for filename, filled in (("shot-list.csv", True), ("shot-template.csv", False)):
            with (folder / filename).open("w", encoding="utf-8-sig", newline="") as stream:
                writer = csv.writer(stream)
                writer.writerow([_safe(translate(cell)) for cell in HEADERS])
                for row in rows():
                    writer.writerow([_safe(translate(cell)) for cell in row] if filled else [row[0]] + [""] * 7)
