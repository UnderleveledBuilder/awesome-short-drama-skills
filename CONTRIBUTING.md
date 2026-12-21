# 参与贡献

## 收录标准

满足以下全部条件：

1. **服务短剧/漫剧创作**：选题、改编、剧本、审稿、分镜、视觉资产、视频提示词、出片，或直接服务这些环节的配套工具（如去 AI 味、通用编剧理论）。
2. **能装进 agent 使用**：标准 `SKILL.md`、Claude Code 插件，或结构清晰的提示词工作流。提示词形式的项目会标 📝。完整应用只收进「相关开源平台」，门槛是 1000★；应用里附带的 SKILL.md 如果能单独装进 agent 使用，可以按 skill 收录。
3. **有说明**：README 写清楚做什么、怎么装。
4. **还在维护**：近 6 个月有更新，或者内容足够稳定、不需要更新。
5. **不涉及真实个人**：不收以真实个人为对象生成内容的项目。

星数不是门槛，冷门但有独到方法的项目同样欢迎。fork 和高度重合的派生版不收，收原版。

## 怎么提交

**不想动代码**：[提交 issue](../../issues/new?template=submit-skill.yml)，填仓库地址和推荐理由即可。

**直接发 PR**：

1. 在 `data/skills.toml` 对应类型的分组下追加一条（字段见下文）。
2. 本地运行（需要 Python 3.11+，无第三方依赖）：

   ```bash
   python3 scripts/refresh.py --only owner/repo   # 抓取星数、许可证等元数据
   python3 scripts/build.py                       # 重新生成 README.md 和英文版 README.en.md
   ```

   跳过这一步也可以，合并后维护者会刷新并生成。
3. 提交 PR。想先自查格式，可以跑 `python3 scripts/build.py --validate`；维护者合并前也会跑。

## 字段说明

```toml
[[skills]]
repo    = "owner/repo"            # 必填，GitHub 仓库
desc    = "一句话说清做什么"         # 必填，≤ 80 字，写具体能力，少用形容词
desc_en = "One-line English desc"  # 可选，英文版用，≤ 260 个字符；不填时英文 README 显示中文
group   = "writing"               # 必填，类型，取值见 data/taxonomy.toml [groups]
stages  = ["drafting", "prompt"]  # 必填，覆盖的创作阶段，见 [stages]
format  = "skill"                 # 必填，skill / prompts / app
lang    = "zh"                    # 必填，zh / en / multi（指 skill 正文的语言）
agents  = ["claude-code"]         # 可选，仓库明确说明支持的 agent，见 [agents]
models  = ["seedance"]            # 可选，仓库明确说明适配的图像/视频模型，见 [models]
install = "npx skills add ..."    # 可选，默认生成 npx skills add owner/repo
name    = "显示名"                 # 可选，默认取仓库名
tier    = "featured"              # 可选，精选；默认 listed
note    = "需要注意的地方"           # 可选，显示在简介下方
note_en = "English note"          # 可选，note 的英文版
skill_paths = ["skills/"]         # 可选，只给 format = "app" 用：只把这些目录下的 SKILL.md 列到网站上
checked = 2026-10-13              # 可选，人工核对日期（TOML 日期，不加引号）
```

`agents` 和 `models` 只填仓库里明确写了的，不要推测。星数、许可证、最近更新时间、skill 数量由 `scripts/refresh.py` 自动抓取，不用手填。

网站项目页另有两份数据：`data/overviews.toml` 是每个项目的编者说明（中英文，写怎么用、具体做法和前提，只写从仓库核实过的事实）；`data/translations.json` 是仓库简介和 SKILL.md 说明的英文译文，以原文为键，原文变了就要重新翻译，新增或缺失的英文译文和其他语言一起进入网站翻译清单。

英文版 README.en.md 的分类名和简介在 `data/taxonomy.toml` 的 `*_en` 字段，界面文字在 `scripts/build.py` 的 `UI`。PR 里不会写英文简介也没关系，维护者合并时补上。

## 新增网页和译文

把中文文章放在 `web/content/zh/`。文件名里的双下划线表示一级路径，例如 `guides__first-shot.html` 会出现在学习中心和 `/guides/first-shot/`。头部注释至少写 `title` 和 `description`，格式可参照现有文章。已有同名英文稿保存在 `web/content/en/`。没有英文稿也能出六种语言。新增教程自动加入学习路线，可以另在 `web/learn/lessons.json` 配置练习。

影片拆解也用同样的教程文件，在头部写 `kind: 案例` 和 `updated: YYYY-MM-DD`。最新案例自动进入学习中心的影片拆解区，旧课仍可通过目录找到。案例和演示只选创作者本人发布的作品、教学或厂商官方实例。注明作者、片名和时间点，或文档名和章节。文末列出来源，不链接竞品。把作者明说的做法和本站的成片观察分开。没有公开示例就提供明确标注的空白模板，不自制替代样片或编造作者提示词。写明允许读者怎样使用所附素材，勿上传未经授权的原片或私人对话。可在一个公共提示的 `<pre data-shared>` 后放逐镜的 `<pre data-shot>`，读者可以组合复制。

1. 用 `python3 scripts/build_site.py --extract 翻译工作目录` 列出每种语言新出现或无效的译文，不改已生成的网站。导出的 JSON 以原文为键，值是第一次出现的页面路径，供译者参考。
2. 将译文补入 `web/i18n/<语言代码>.json`，以同一段原文为键，值写纯文本译文。代码是 `zh`、`en`、`ja`、`ko`、`de` 和 `pt-BR`。保留所有 `{0}`、`{1}` 等占位符，可以按语法调整顺序。英文样稿的页面说明也要补中文。项目名、安装命令、样稿原文和实测原始材料保留原样。网页脚本需要显示的文字写进 HTML 正文或 `data-i18n-*` 属性，脚本读取它们。
3. 跑 `python3 scripts/test_locales.py` 和 `python3 scripts/build_site.py`。构建只读取本地文件，遇到缺译、空译文或占位符不匹配会报错。生成站点包含同篇切换、规范网址、站点地图和各语言的 `llms.txt`，中文在根目录，其他语言在 `/en/`、`/ja/`、`/ko/`、`/de/`、`/pt-br/`。

## 收录徽章

项目被收录后，可以在自己的 README 里加上收录徽章，代码见 [README 的「收录徽章」一节](README.md#badge)。

## 不收录的项目

看过但决定不收的项目记在 `data/ignore.toml`，并写明原因，这样 `discover.py` 不会再把它们列为候选。

## 维护者工作流

| 脚本 | 作用 |
|---|---|
| `scripts/refresh.py` | 刷新元数据，报告改名、失效、归档、久未更新的仓库 |
| `scripts/build.py` | 生成 README.md 和 README.en.md；`--check` 检查是否最新，`--validate` 只校验数据 |
| `scripts/discover.py` | 按 taxonomy.toml 里的关键词搜候选项目，输出待审清单 |
| `scripts/index_skills.py` | 抓取每个仓库的 SKILL.md 名字和说明，写入 `data/skill_index.json` |
| `scripts/text_changes.py` | 列出本次刷新里新增或改动的仓库简介和 SKILL.md 说明（网站会直接展示），每周开成 issue 供人工过目 |
| `scripts/build_site.py` | 生成网站 [shortdramaskills.com](https://shortdramaskills.com) 到 `web/dist/`；`--serve` 本地预览 |
| `functions/_middleware.js` | 网站访问日志，写入 Cloudflare Analytics Engine（绑定名 `CRAWL_LOG`）；爬虫记 UA 和 IP，真人只记页面、来源、国家和网络运营商 |

每周一自动刷新元数据和 SKILL.md 索引、重新生成 README，并把新候选和第三方文字的变化开成 issue；网站在 Cloudflare Pages 上随每次推送重新生成。
