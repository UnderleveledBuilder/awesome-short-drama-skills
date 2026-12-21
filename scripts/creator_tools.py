"""Server-rendered worksheets for the browser-only film tools."""
from html import escape

import creator_templates
import workshops


def metric(key, name, value, main=False):
    return (f'<div class="ct-metric{" ct-main" if main else ""}">'
            f'<span>{name}</span><strong data-result="{key}">{value}</strong></div>')


def export_controls():
    return '''<div class="ct-actions">
        <button type="button" class="btn primary" data-export>下载 CSV 表格</button>
        <button type="button" class="btn" data-restore>重置表格</button>
        <button type="button" class="btn" data-undo hidden>撤销重置</button>
    </div>'''


def budget():
    # Monetary inputs are in a single user-selected unit. No exchange rates.
    fields = [
        ("count", "镜头数", "", 1, 1000, 1),
        ("seconds", "每条生成秒数", "", 0.01, 600, 0.01),
        ("takes", "每镜生成次数（含重做）", 1, 1, 100, 1),
        ("rate", "每秒生成费", "", 0, 10000, "0.00000001"),
        ("art", "剧本与参考图", 0, 0, 10000000, 0.01),
        ("audio", "配音与音乐", 0, 0, 10000000, 0.01),
        ("edit", "剪辑与其他支出", 0, 0, 10000000, 0.01),
    ]
    inputs = ''.join(f'<label><span>{label}</span><input name="{key}" type="number" '
                     f'inputmode="{"numeric" if step == 1 else "decimal"}" value="{v}" required '
                     f'min="{low}" max="{high}" step="{step}"></label>'
                     for key, label, v, low, high, step in fields)
    return f'''<div class="ct-display" aria-live="polite">
        {metric("total", "预计总支出", "—", True)}
        {metric("billed", "计费秒数", "—")}
        {metric("generation", "视频生成费", "—")}
        {metric("extra", "其他费用合计", "—")}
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
    <p>按条计费用镜头数 × 每镜生成次数 × 每条生成费。按秒计费用镜头数 × 每镜生成次数 × 每条生成秒数 × 每秒生成费。每镜多做一次，就把每镜生成次数加一，对照两次总价。</p>
    <p>按生成时长收费时，填写实际生成的秒数。混用不同单价或计费方式时，分批算生成费。剧本、配音、剪辑等共用支出只填一次。</p>
    <a href="/guides/can-ai-short-drama-make-money/#sources">查看制作成本案例和报道来源</a></section>'''


def timeline():
    episode = ''.join(f'<span data-seconds="{row[4]}">{escape(row[6])}</span>'
                      for row in creator_templates.rows())
    return f'''<div class="ct-display" aria-live="polite">
        {metric("time", "合计时长（分、秒）", "—", True)}
        {metric("shots", "片段数", "—")}
        {metric("average", "平均每段（秒）", "—")}
    </div>
    <div class="ct-paper">
        <div class="ct-strip" aria-hidden="true"></div>
        <template id="ct-episode">{episode}</template>
        <ol class="ct-list"><li class="ct-shot">
          <b class="ct-number">01</b>
          <label><span>镜头或片段内容</span><input type="text" maxlength="180" name="shot"></label>
          <label><span>时长（秒）</span><input name="duration" type="number" min="0.01" max="3600" step="0.01" inputmode="decimal" required></label>
          <div class="ct-range"><span>起止时间</span><output>—</output></div>
          <button type="button" class="btn" data-remove>移除</button>
        </li></ol>
        <button type="button" data-add class="btn">＋ 添加镜头</button>
        <p class="ct-note">每行填一个镜头或一段素材，时长 0.01 到 3600 秒，最多 200 行。</p>
        <p class="ct-error" role="alert" hidden>检查标出的时长，每镜最多保留两位小数。</p>
        <span hidden data-id>序号</span><span hidden data-start>开始（秒）</span><span hidden data-end>结束（秒）</span>
        {export_controls()}
    </div>
    <section class="ct-more" data-episode hidden>
    <h2>弗曳哥第三集的两段转焦</h2>
    <p>原片 01:58–02:28 和 04:25–04:43 共 48 秒。表内将两段连排，从零计时。每行是一段看片区间，可能包含多个镜头。</p>
    <a href="{creator_templates.PATH}#storyboard">对照原片时间和画面</a></section>
    <section class="ct-more" data-timing><h2>怎么计算起止时间？</h2>
    <p>每一行从上一行结束时算起。叠化时，从其中一行扣除重叠秒数。</p>
    <a href="{creator_templates.PATH}#storyboard">看弗曳哥原片分析，带入两段时长</a></section>'''


def continuity():
    fields = ("发型与发饰", "服装与配饰", "道具与持握手", "视线方向", "人物位置", "主光方向")
    rows = ''.join(f'''<fieldset>
        <legend>{name}</legend>
        <div class="ct-pair">
        <label><span>前一镜结束</span><input type="text" maxlength="180"></label>
        <label><span>下一镜开头</span><input type="text" maxlength="180"></label>
        <output data-i18n-same="相同" data-i18n-change="有变化" data-i18n-missing="待填写">待填写</output>
        </div></fieldset>''' for name in fields)
    return f'''<div class="ct-display" aria-live="polite">
        {metric("change", "需核对的变化", "0", True)}
        {metric("same", "相同", "0")}{metric("missing", "待填写", str(len(fields)))}
    </div>
    <div class="ct-paper"><span hidden data-item>核对项目</span><span hidden data-status>比对结果</span>{rows}
        <button class="btn" type="button" data-next>继续核对下一组</button>
        <p class="ct-note">下一镜会移到前一镜的位置。要保留这一组，请先下载对照表。</p>
        <button class="btn" type="button" data-back hidden>撤销移动</button>
        {export_controls()}
    </div>
    <section class="ct-more"><h2>换手、换光，哪些需要重拍？</h2>
    <p>换手时先检查中间是否有交接动作。反打时画面左右可能翻转，先按房间里的窗户位置核对光源。手动填入两镜细节，工具只比对文字，忽略首尾空格，不会识别图片或判断对错。</p>
    <a href="/guides/character-design/#foyege">看弗曳哥如何为角色定妆</a></section>'''


# Only options demonstrated in the linked workflow, grouped by tutorial family.
# Multiple workflows in one family need not work together in one generation.
WAYS = {
    "still": "单张首帧", "end": "指定尾帧", "cast": "另加角色参考",
    "extend": "视频续写",
}
SETUPS = {
    "seedance": ("still end cast", "首尾帧模式控制起点和终点。另加角色素材时，换全能参考并分别绑定素材。"),
    "kling": ("still end cast", "普通版可加尾帧。Omni 可用角色元素换场景，拍单镜头时关闭多镜头。"),
    "wan": ("still end cast extend", "视频续写按总时长设置，包含保留的开头。另加角色图用参考生视频。"),
    "hailuo": ("still end", "海螺 2.3 只读首帧。要指定结尾姿势，换 MiniMax H3 的首尾帧模式。"),
    "veo": ("still end", "在 Flow 里用 Frames 指定首帧或首尾帧。切换模式后重新核对型号。"),
    "runway": ("still", "首帧确定构图，文字描述运动。Gen-4.5 支持 2 到 10 秒。"),
    "grok": ("still end", "Grok 1.5 的 HTTP 接口用 image 指定首帧，再用 last_frame 指定尾帧。"),
}


def models():
    cards = []
    for key, name, _, _ in workshops.MODELS:
        ways, setup = SETUPS[key]
        url = f'/guides/{key}-image-to-video/'
        examples = ''.join(f'<li>{WAYS[k]}</li>' for k in ways.split())
        cards.append(f'''<article class="ct-model" data-alias="{key}" data-ways="{ways}">
            <h2>{escape(name)}</h2><ul>{examples}</ul><p>{setup}</p>
            <div><a href="{url}#start">查看操作步骤</a><a href="{url}#sources">资料出处</a></div>
        </article>''')
    options = ''.join(f'<option value="{key}">{name}</option>' for key, name in WAYS.items())
    return f'''<div class="ct-display ct-filters">
        <label><span>我需要</span><select name="way"><option value="">全部拍法</option>{options}</select></label>
        <label><span>搜索型号</span><input type="search" name="query" maxlength="80" placeholder="例如 Kling"></label>
        <div class="ct-metric" aria-live="polite"><span>匹配</span><strong data-result="matches">7</strong></div>
        <button class="btn" type="button" data-reset>清除筛选</button>
    </div>
    <p class="ct-note">按教程中核实过的拍法筛选。不同模式可能需要切换型号，未列出的功能请核对当前版本。</p>
    <p data-empty role="status" hidden>没有匹配的模型。清除筛选后再选一种拍法。</p>
    <div class="ct-models">{''.join(cards)}</div>
    <section class="ct-more"><h2>怎样核对型号和入口？</h2>
    <p>先确认使用的是网页还是接口，再核对型号和参考图模式。这里列的是资料能确认的输入方式，不能据此判断哪款画面更好。</p>
    <a href="/guides/image-to-video/">了解不同的图生视频方式</a></section>'''


TOOLS = (
    ("production-cost", "AI 短剧制作成本计算器", "按条或按秒计算生成费和重做成本",
     "选择按条或按秒计费，输入镜头数、生成次数和单价，估算视频、参考图、声音和剪辑总成本。单价按你的账单填写。", budget),
    ("shot-duration", "分镜时长计算器", "逐镜排时间、下载分镜表",
     "改镜头内容和秒数，自动排出每镜起止时间、成片总时长和平均镜头长度。下载表格交给剪辑师。", timeline),
    ("video-models", "七种图生视频模型对比", "按首尾帧、角色参考和续写选模型",
     "按手里的素材筛选模型，查看具体型号、输入方式和镜头时长，直达操作步骤与资料出处。", models),
    ("character-continuity", "角色连续性检查表", "手动记录服装、道具和光线，自动标出文字差异",
     "手动记录两镜的发型、衣服、道具、视线、位置和主光。自动标出文字差异，不上传也不识别图片。", continuity),
)


def pages(site):
    for slug, heading, promise, description, render in TOOLS:
        path = f"/tools/{slug}/"
        body = f'''<article class="creator-tool" data-creator="{slug}">
        {site.h1("zh", heading)}
        <p class="lead">{description}</p>
        <noscript>启用 JavaScript 后可在浏览器里使用工具。</noscript>
        {render()}
        <p class="ct-note">输入仅在本页处理，离开或刷新前请保存需要的内容。</p>
        <a class="ct-all" href="/tools/">全部免费创作工具</a>
        </article>'''
        site.page("zh", path, title=f"{heading} | {promise}", description=description,
                  body=body, crumbs=[("免费创作工具", "/tools/"), (heading, path)],
                  lastmod="2026-12-21", wide=True)
