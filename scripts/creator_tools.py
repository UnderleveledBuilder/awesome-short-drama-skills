"""Server-rendered examples for the browser-only film tools."""
from html import escape

import creator_templates
import workshops


def metric(key, name, value, main=False):
    return (f'<div class="ct-metric{" ct-main" if main else ""}">'
            f'<span>{name}</span><strong data-result="{key}">{value}</strong></div>')


def export_controls():
    return '''<div class="ct-actions">
        <button type="button" class="btn primary" data-export>下载 CSV 表格</button>
        <button type="button" class="btn" data-restore>恢复示例</button>
        <button type="button" class="btn" data-undo hidden>撤销恢复</button>
    </div>'''


def budget():
    # Monetary inputs are in a single user-selected unit. No exchange rates.
    fields = [
        ("count", "镜头数", 5, 1, 1000, 1),
        ("seconds", "每条生成秒数", 5, 0.01, 600, 0.01),
        ("takes", "每镜生成次数（含重做）", 2, 1, 100, 1),
        ("rate", "每秒生成费", "0.80", 0, 10000, "0.00000001"),
        ("art", "剧本与参考图", 20, 0, 10000000, 0.01),
        ("audio", "配音与音乐", 15, 0, 10000000, 0.01),
        ("edit", "剪辑与其他支出", 25, 0, 10000000, 0.01),
    ]
    inputs = ''.join(f'<label><span>{label}</span><input name="{key}" type="number" '
                     f'inputmode="{"numeric" if step == 1 else "decimal"}" value="{v}" required '
                     f'min="{low}" max="{high}" step="{step}"></label>'
                     for key, label, v, low, high, step in fields)
    return f'''<div class="ct-display" aria-live="polite">
        {metric("total", "预计总支出", "100.00", True)}
        {metric("billed", "计费秒数", "50")}
        {metric("generation", "视频生成费", "40.00")}
        {metric("extra", "其他费用合计", "60.00")}
    </div>
    <div class="ct-paper">
        <div class="ct-grid">
        <label><span>计费方式</span><select name="basis">
            <option value="second" data-i18n-rate="每秒生成费" data-i18n-billed="计费秒数">按秒计费</option>
            <option value="clip" data-i18n-rate="每条生成费" data-i18n-billed="生成条数">按条计费</option>
        </select></label>
        {inputs}
        <label><span>币种</span><select name="unit">
            <option translate="no">CNY</option><option translate="no">USD</option>
            <option translate="no">JPY</option><option translate="no">KRW</option>
            <option translate="no">EUR</option><option translate="no">BRL</option>
        </select></label></div>
        <p class="ct-note">直接填每条或每秒的单价，最多八位小数。合计生成费后四舍五入到两位小数。币种仅作标注，不换汇。</p>
        <p class="ct-error" role="alert" hidden>检查标出的数字，镜头数和生成次数要填正整数。其他项目请填有效范围内的数值。</p>
        {export_controls()}
    </div>
    <section class="ct-more"><h2>重做一次要多花多少钱？</h2>
    <p>按条计费用镜头数 × 每镜生成次数 × 每条生成费。按秒计费用镜头数 × 每镜生成次数 × 每条生成秒数 × 每秒生成费。示例中五个镜头各生成两条，每条五秒，合计按 50 秒计费。每秒按 0.8 元举例，每镜再重做一次就多花 20 元。</p>
    <p>上面的 50 秒素材即使只剪出 15 秒成片，生成费仍按 50 秒算。混用不同单价或计费方式时，分批算生成费。剧本、配音、剪辑等共用支出只填一次。</p>
    <a href="/guides/can-ai-short-drama-make-money/#sources">查看制作成本案例和报道来源</a></section>'''


def timeline():
    shots = (("两人同框", 3), ("手机亮起", 2), ("她差点笑了", 4), ("翻扣手机", 3), ("他接过伞", 3))
    episode = ''.join(f'<span data-seconds="{seconds}">{escape(action)}</span>'
                      for _, seconds, _, action, _ in creator_templates.SHOTS)
    rows = []
    start = 0
    for i, (name, seconds) in enumerate(shots, 1):
        rows.append(f'''<li class="ct-shot">
          <b class="ct-number">{i:02}</b>
          <label><span>镜头内容</span><input type="text" maxlength="180" name="shot" data-i18n-example="{name}" placeholder="{name}"></label>
          <label><span>时长（秒）</span><input name="duration" type="number" min="0.01" max="3600" step="0.01" inputmode="decimal" value="{seconds}" required></label>
          <div class="ct-range"><span>起止时间</span><output>00:{start:02}.00 – 00:{start+seconds:02}.00</output></div>
          <button type="button" class="btn" data-remove>移除</button>
        </li>''')
        start += seconds
    return f'''<div class="ct-display" aria-live="polite">
        {metric("time", "成片时长（分、秒）", "00:15.00", True)}
        {metric("shots", "镜头数", "5")}
        {metric("average", "平均每镜（秒）", "3")}
    </div>
    <div class="ct-paper">
        <div class="ct-strip" aria-hidden="true"></div>
        <template id="ct-episode">{episode}</template>
        <ol class="ct-list">{''.join(rows)}</ol>
        <button type="button" data-add class="btn">＋ 添加镜头</button>
        <p class="ct-note">每镜输入 0.01 到 3600 秒，最多 200 镜。</p>
        <p class="ct-error" role="alert" hidden>检查标出的时长，每镜最多保留两位小数。</p>
        <span hidden data-id>镜号</span><span hidden data-start>开始（秒）</span><span hidden data-end>结束（秒）</span>
        {export_controls()}
    </div>
    <section class="ct-more" data-episode hidden>
    <h2>第一集的 12 个镜头</h2>
    <p>已载入竖屏剧本示例中的动作和时长。修改秒数后，后续镜头的起止时间会一起调整。</p>
    <a href="{creator_templates.PATH}#storyboard">对照这一集的原始分镜表</a></section>
    <section class="ct-more" data-rehearsal><h2>五个镜头怎么剪成 15 秒？</h2>
    <p>两人同框留 3 秒，手机特写留 2 秒，鼓手的反应留 4 秒，扣手机和递伞各留 3 秒。起点取上一镜的终点，按硬切连续相加。有叠化时从其中一镜扣掉重叠秒数。</p>
    <a href="/guides/foyege-ai-film/#rushes">对照五段原片和剪辑表</a></section>'''


def continuity():
    fields = (
        ("发型与发饰", "低马尾", "低马尾"), ("服装与配饰", "黑外套，银耳钉", "黑外套，银耳钉"),
        ("道具与持握手", "右手拿伞", "左手拿伞"), ("视线方向", "看向画面左侧", "看向画面左侧"),
        ("人物位置", "窗边", "窗边"), ("主光方向", "窗光从左侧来", "窗光从右侧来"),
    )
    rows = ''.join(f'''<fieldset>
        <legend>{name}</legend>
        <div class="ct-pair">
        <label><span>前一镜结束</span><input type="text" maxlength="180" data-i18n-example="{left}" placeholder="{left}"></label>
        <label><span>下一镜开头</span><input type="text" maxlength="180" data-i18n-example="{right}" placeholder="{right}"></label>
        <output data-i18n-same="相同" data-i18n-change="有变化" data-i18n-missing="待填写">{"相同" if left == right else "有变化"}</output>
        </div></fieldset>''' for name, left, right in fields)
    return f'''<div class="ct-display" aria-live="polite">
        {metric("change", "需核对的变化", "2", True)}
        {metric("same", "相同", "4")}{metric("missing", "待填写", "0")}
    </div>
    <div class="ct-paper"><span hidden data-item>核对项目</span><span hidden data-status>比对结果</span>{rows}
        <button class="btn" type="button" data-next>继续核对下一组</button>
        <p class="ct-note">下一镜会移到前一镜的位置。要保留这一组，请先下载对照表。</p>
        <button class="btn" type="button" data-back hidden>撤销移动</button>
        {export_controls()}
    </div>
    <section class="ct-more"><h2>换手、换光，哪些需要重拍？</h2>
    <p>前一镜右手拿伞，下一镜变成左手，先找中间有没有换手的动作。反打时画面左右可能翻转，先按房间里的窗户位置核对光源。手动填入两镜细节，工具只比对文字，忽略首尾空格，不会识别图片或判断对错。</p>
    <a href="/guides/character-design/#audition">查看角色定妆和服装参考</a></section>'''


# Only options demonstrated in the linked workflow, grouped by tutorial family.
# Multiple workflows in one family need not work together in one generation.
WAYS = {
    "still": "单张首帧", "end": "指定尾帧", "cast": "另加角色参考",
    "extend": "视频续写", "test": "本站有对比原片",
}
SETUPS = {
    "seedance": ("still end cast", "首尾帧模式拍 5 秒。另加定妆照时，换全能参考并分别绑定素材。"),
    "kling": ("still end cast", "普通版可加尾帧。用 Omni 的角色元素换场景，拍单镜头时关闭多镜头。"),
    "wan": ("still end cast extend", "保留开头 2 秒并续写到第 5 秒，总时长填 5 秒。另加角色图用参考生视频。"),
    "hailuo": ("still end", "海螺 2.3 用单图拍 6 秒。要指定结尾姿势，换 MiniMax H3 的首尾帧模式。"),
    "veo": ("still end", "在 Flow 里用 Frames 设置画面，拍 6 秒再剪到 5 秒。换模式要复查型号。"),
    "runway": ("still", "先定好角度和构图，再用动作提示词拍 5 秒。拍反打时先另做反向首帧。"),
    "grok": ("still end test", "对照同一指令下的单图和首尾帧原片。两次设置的时长也不同，效果差异不能全算在尾帧上。"),
}


def models():
    cards = []
    for key, name, _, _ in workshops.MODELS:
        ways, setup = SETUPS[key]
        url = f'/guides/{key}-image-to-video/'
        examples = ''.join(f'<li>{WAYS[k]}</li>' for k in ways.split())
        cards.append(f'''<article class="ct-model" data-alias="{key}" data-ways="{ways}">
            <h2>{escape(name)}</h2><ul>{examples}</ul><p>{setup}</p>
            <div><a href="{url}#start">参数和提示词</a><a href="{url}#sources">资料出处</a></div>
        </article>''')
    options = ''.join(f'<option value="{key}">{name}</option>' for key, name in WAYS.items())
    return f'''<div class="ct-display ct-filters">
        <label><span>我需要</span><select name="way"><option value="">全部拍法</option>{options}</select></label>
        <label><span>搜索型号</span><input type="search" name="query" maxlength="80" placeholder="例如 Kling"></label>
        <div class="ct-metric" aria-live="polite"><span>匹配</span><strong data-result="matches">7</strong></div>
        <button class="btn" type="button" data-reset>清除筛选</button>
    </div>
    <p class="ct-note">按教程中核实过的拍法筛选。目前只有 Grok 附两段对比原片。不同模式可能需要切换型号，未列出的功能请核对当前版本。</p>
    <p data-empty role="status" hidden>没有匹配的模型。清除筛选后再选一种拍法。</p>
    <div class="ct-models">{''.join(cards)}</div>
    <section class="ct-more"><h2>如何比较实际效果？</h2>
    <p>用相同的首帧、动作和时长，逐次记录实际输入、输出时长和失败片段。此处只有 Grok 提供这组抬眼动作的双片对照，其他型号按对应资料整理。</p>
    <a href="/guides/grok-image-to-video/#compare">同步播放两段 Grok 原片</a></section>'''


TOOLS = (
    ("production-cost", "AI 短剧制作成本计算器", "按条或按秒计算生成费和重做成本",
     "选择按条或按秒计费，输入镜头数、生成次数和单价，估算视频、参考图、声音和剪辑总成本。预填数字仅作示例。", budget),
    ("shot-duration", "分镜时长计算器", "逐镜排时间、下载分镜表",
     "改镜头内容和秒数，自动排出每镜起止时间、成片总时长和平均镜头长度。下载表格交给剪辑师。", timeline),
    ("video-models", "七种图生视频模型对比", "按首尾帧、角色参考和续写选模型",
     "按手里的素材筛选模型，查看具体型号、输入方式和镜头时长，直达对应的提示词与文档依据。", models),
    ("character-continuity", "角色连续性检查表", "手动记录服装、道具和光线，自动标出文字差异",
     "手动记录两镜的发型、衣服、道具、视线、位置和主光。自动标出文字差异，不上传也不识别图片。", continuity),
)


def pages(site):
    for slug, heading, promise, description, render in TOOLS:
        path = f"/tools/{slug}/"
        body = f'''<article class="creator-tool" data-creator="{slug}">
        {site.h1("zh", heading)}
        <p class="lead">{description}</p>
        <noscript>当前展示静态示例。启用 JavaScript 后可在浏览器里使用工具。</noscript>
        {render()}
        <p class="ct-note">输入仅在本页处理，离开或刷新前请保存需要的内容。</p>
        <a class="ct-all" href="/tools/">全部免费创作工具</a>
        </article>'''
        site.page("zh", path, title=f"{heading} | {promise}", description=description,
                  body=body, crumbs=[("免费创作工具", "/tools/"), (heading, path)],
                  lastmod="2026-12-21", wide=True)
