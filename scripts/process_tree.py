"""Direct links to the work, separate from definitions, tools and evidence."""
from html import escape

from workshops import MODELS
from creator_tools import TOOLS

FILM = "foyege-ai-film"

# (label, deliverable, [(question, article, section, optional search vocabulary)])
# Numbers refer to the article's existing part-N anchors. The film uses named
# anchors so rearranging the lessons doesn't break links to individual shots.
PROCESS = (
    ("定选题", "一张选题卡", (
        ("第三集为什么让观众先看见楼上的人？", FILM, "story", "pitch"),
        ("谁想要什么，谁挡着他？", "how-to-pick-short-drama-topic", 2, "pitch"),
        ("这部剧写给谁看？", "how-to-pick-short-drama-topic", 3, ""),
        ("一个点子撑得起几十集吗？", "how-to-pick-short-drama-topic", 5, "series"),
    )),
    ("写剧本", "一场能拍的戏", (
        ("怎么把人物选择写成看得见的动作？", FILM, "practice", "script"),
        ("怎么把故事铺成 60 集大纲？", "60-episode-outline-tested", "quick-prompt", "series"),
        ("开头三秒怎么留住人？", "short-drama-hooks", 3, "hook"),
        ("场次、动作和台词按什么格式写？", "vertical-drama-script-format", "quick-prompt", "script"),
        ("怎么让 AI 先给几个方向再动笔？", "write-script-with-ai", "quick-prompt", "pitch"),
        ("集尾停在哪儿，观众想看下一集？", "short-drama-hooks", 4, "hook"),
        ("交稿前怎么查出人物和情节矛盾？", "common-ai-script-problems", 8, "script"),
    )),
    ("拆分镜", "标好秒数的镜头表", (
        ("怎样把第三集的两次转焦写进分镜表？", FILM, "shot-lab", "board"),
        ("镜头究竟该怎么动", FILM, "camera-move", "camera"),
        ("每个镜头的景别、动作和台词怎么写？", "seedance-prompt-guide", 4, "board"),
        ("按秒写分镜，有可以照填的模板吗？", "seedance-prompt-guide", 7, "board"),
    )),
    ("定画面质感", "一张能试拍的写实底图", (
        ("弗曳哥怎么做写实人像和转脸镜头？", FILM, "texture", "texture"),
        ("皮肤像蜡像，哪些参数值得试？", FILM, "skin", "skin"),
        ("画面太平，怎么用光影拉开层次？", FILM, "light", "light"),
        ("写实底图的提示词怎么写？", FILM, "image-prompt", "image"),
    )),
    ("角色设计与场景", "试镜、定妆、场景和站位图", (
        ("选角怎样给人物的反差留余地？", FILM, "casting", "casting"),
        ("为什么弗曳哥先定马尔芙的长相？", "character-design", "foyege", "foyege"),
        ("十几个写实版本里，怎样选一张脸？", "character-design", "audition", "casting"),
        ("如何写角色卡和生图提示词？", "character-design", "brief", "casting"),
        ("换衣服和发型，怎样还认得出来？", "character-design", "costume", "casting"),
        ("需要哪些人物和场景参考图？", FILM, "assets", "reference"),
        ("换个镜头，怎样让人看起来还是同一个？", FILM, "identity", "identity"),
        ("同一个房间，换个角度怎么保持一致？", FILM, "location", "location"),
        ("两个人坐哪边，镜头摆在哪儿？", FILM, "layout", "blocking"),
        ("Seedance 拦了人脸参考图，怎么查原因？", "seedance-face-rules-tested", 4, "face"),
    )),
    ("生成视频", "看模型输入、设置与结果", (
        ("五秒转脸在视频面板里怎么设？", FILM, "first-take", "generate"),
        ("不同模型怎么用？按素材和镜头选", "image-to-video", "choose", "motion"),
        *((f"{label} · {goal}", f"{slug}-image-to-video",
           "prompt", slug) for slug, label, goal, _ in MODELS),
        ("图生视频怎么写动作提示词？", FILM, "beat", "motion"),
        ("怎样把表演动作写进提示词？", FILM, "generate", "generate"),
        ("人物一动就换脸、画面发糊，先查哪里？", FILM, "quality-check", "quality"),
        ("台词、吸气和垂眼，怎样错开时间？", FILM, "performance", "performance"),
        ("连续切镜后，道具和人物为什么错位？", "seedance-multi-shot-tested", 4, "blocking"),
    )),
    ("剪画面和声音", "一段声画接得上的戏", (
        ("舞会预告为什么先拍手，再露脸？", FILM, "rushes", "editing"),
        ("下一句已经响了，画面为什么还留在听者脸上？", FILM, "sound", "editing"),
        ("怎样用人声和音乐表现注意力变化？", FILM, "mix", "editing"),
        ("怎样检查还缺哪些镜头？", FILM, "review", "editing"),
    )),
    ("调色和导出", "从成片检查到发布", (
        ("短片怎么导出，交片前怎么检查？", FILM, "delivery", "delivery"),
        ("怎么让 AI 人像有电影质感？", "cinematic-ai-video", "plan", "texture"),
        ("看弗曳哥第三集雪地戏", FILM, "film", "delivery"),
        ("不同镜头的颜色怎么统一？", FILM, "grade", "grade"),
        ("上传 YouTube 用什么编码和帧率？", FILM, "export", "delivery"),
    )),
)

REFERENCE = (
    ("模板和免费工具", "剧本、分镜、预算与接戏", (
        ("一个人做 AI 短片，时间和费用怎么算？", "ai-film-budget", "plan", "cost"),
        ("看原作怎么写动作，下载剧本和分镜模板", "/templates/vertical-drama-script/", "", "script"),
        ("如何计算整部 AI 短剧制作成本？", "/tools/production-cost/", "", "cost"),
        ("怎么排每个镜头的起止时间？", "/tools/shot-duration/", "", "board"),
        ("怎么按首尾帧、角色参考、续写筛选模型？", "/tools/video-models/", "", "motion"),
        ("怎样查前后镜头的角色、服装和道具穿帮？", "/tools/character-continuity/", "", "casting"),
        ("第三集两次转焦，各让观众看见了什么？", "/watch/foyege/", "compare", "motion"),
    )),
    ("影片拆解", "作品与幕后", (
        ("《哈利·波特》女版马尔福的 AI 影片怎么拍？", FILM, "overview", "film"),
        ("《Air Head》怎样拍出气球主角？", "air-head-ai-film", "plan", "casting"),
        ("《ANCESTRA》实拍与 AI 镜头怎样衔接？", "ancestra-ai-film", "plan", "motion"),
        ("弗曳哥的马尔芙为什么让人想追？", "character-design", "foyege", "foyege"),
        ("弗曳哥演示时，哪些设置能看清？", FILM, "watch", "film"),
        ("第三集的两次转焦分别让谁看见了马尔芙？", FILM, "snow", "film"),
        ("几秒的 AI 视频怎么剪成一场连贯的戏？", "continuous-ai-video", "plan", "motion"),
        ("舞会预告最后一只手留下什么悬念？", FILM, "ball", "film"),
        ("一个新鲜设定，怎么变成能追下去的故事？", FILM, "story", "film"),
    )),
    ("基础概念", "短剧、智能体和 Skill", (
        ("从剧本到上线要经过哪几步？", "what-is-ai-short-drama", 2, "workflow"),
        ("智能体和聊天框有什么区别？", "what-is-an-agent", 2, "agent"),
        ("一个 Skill 文件夹里有什么？", "what-is-an-agent-skill", 2, ""),
        ("短剧 Skill 能替我做哪些事？", "what-is-a-short-drama-skill", 2, ""),
    )),
    ("选工具和安装", "视频模型与 Skill", (
        ("Seedance 的几个版本差在哪儿？", "what-is-seedance", 2, ""),
        ("怎么按视频模型选 Skill？", "how-to-choose", 2, ""),
        ("怎么查许可证能不能商用？", "how-to-choose", 5, ""),
        ("怎么用一行命令安装 Skill？", "install", 2, "install"),
        ("千问、豆包里怎么手动装？", "install", 4, "install"),
    )),
    ("盲测和成本", "原稿对比、账单和用时", (
        ("写剧本该选哪个模型？", "best-ai-model-for-short-drama-scripts", 8, "model"),
        ("写到第一集，每一步花多少钱？", "ai-script-cost-and-wait", 2, "cost"),
        ("每一步要等多久？", "ai-script-cost-and-wait", 3, "cost"),
        ("一次问完和分三轮聊，哪种更好？", "ways-to-ask-ai-for-a-script", 3, ""),
        ("让 AI 定选题，装 Skill 有用吗？", "ai-topic-skills-tested", 2, ""),
        ("把 Skill 贴进聊天框和装进智能体差多少？", "does-a-skill-help", 4, "agent"),
    )),
    ("发行与收入", "分账、卖稿和接单", (
        ("平台分账有什么门槛？", "can-ai-short-drama-make-money", 2, "income"),
        ("写完剧本能卖给谁？", "can-ai-short-drama-make-money", 3, "income"),
        ("接制作单要算哪些成本？", "can-ai-short-drama-make-money", 4, "income"),
        ("给海外竖屏剧平台供稿有哪些路？", "can-ai-short-drama-make-money", 5, "income"),
    )),
)


TITLES = {f"/tools/{slug}/": title for slug, title, *_ in TOOLS}
TITLES["/templates/vertical-drama-script/"] = "竖屏短剧剧本模板"
TITLES["/watch/foyege/"] = "弗曳哥的写实人像与镜头设计"


def _branch(label, outcome, questions, number=""):
    rows = []
    for question, slug, part, key in questions:
        anchor = f"part-{part}" if isinstance(part, int) else part
        tag = '<small>示例</small>' if number and not rows else ""
        path = slug if slug.startswith("/") else f"/guides/{slug}/"
        target = f"{path}#{anchor}" if anchor else path
        name = f' data-i18n-name="{escape(TITLES[slug])}"' if slug in TITLES else ""
        if (slug == FILM and anchor == "overview") or (slug != FILM and anchor == "plan"):
            name += f' data-search-slug="{escape(slug)}"'
        rows.append(f'<li data-topic="{key}"{name}><a href="{target}">{tag}{escape(question)}</a></li>')
    prefix = f'<span class="pt-number" aria-hidden="true">{number}</span>' if number else ""
    return (f'<details><summary>{prefix}<strong>{escape(label)}</strong>'
            f'<span class="pt-result">{escape(outcome)}</span></summary>'
            f'<ul>{"".join(rows)}</ul></details>')


def render():
    work = "".join(_branch(*step, f"{i:02}") for i, step in enumerate(PROCESS, 1))
    reference = "".join(_branch(*group) for group in REFERENCE)
    return f"""<div id="process-tree" class="process-tree">
      <form class="pt-search" role="search" aria-label="按制作问题查找" hidden>
        <input type="search" aria-label="搜索制作问题" placeholder="搜问题，比如皮肤像蜡像、画面糊、分镜" autocomplete="off">
        <span role="status" aria-live="polite"><span class="pt-count"></span></span>
        <button type="reset">清空</button>
      </form>
      <p class="pt-empty" role="status" hidden>没找到相关问题。换个关键词，或清空搜索查看全部步骤。</p>
      <div class="pt-columns">
        <section class="pt-work"><h2>制作流程<small>从选题到交片</small></h2>{work}</section>
        <section class="pt-reference"><h2>资料库</h2>{reference}</section>
      </div>
    </div>"""
