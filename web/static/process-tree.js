// Search vocabulary only. All reader-facing labels live in the translated HTML.
(() => {
  const tree = document.querySelector("#process-tree");
  if (!tree) return;
  const aliases = {
    casting: "角色形象设计|人物形象|人物设计|试镜|选角|塑造角色|造型|人设|定妆|造型设计|character design|casting|wardrobe|キャラクター|配役|캐릭터|Figurendesign|personagem",
    foyege: "弗曳哥|马尔芙|马尔福|foyege|malfoy|角色设计|为什么火",
    seedance: "即梦|豆包|seedance|全能参考|首尾帧|参考图|jimeng",
    kling: "可灵|kling|omni|主体绑定|multi-shot|多镜头",
    wan: "万相|通义|wan|百炼|续写|alibaba",
    hailuo: "海螺|hailuo|minimax|h3|首尾帧",
    veo: "veo|flow|谷歌|google|帧转视频",
    runway: "runway|gen4|gen-4|gen 4",
    grok: "grok|imagine|样片|实拍|首尾帧|xai|实测|对照|video samples",
    texture: "画质|画面质感|电影感|电影质感|画面廉价|塑料感|cinematic|film look|image quality|texture|映画のような|質感|画質|영화 같은|질감|화질|filmlook|bildqualität|textur|cinematográfico|qualidade de imagem|textura",
    skin: "画质|质感|蜡像|蜡脸|蜡感|假脸|皮肤太假|皮肤像塑料|磨皮|毛孔|肤质|waxy|wax skin|plastic skin|skin texture|skin detail|蝋人形|肌の質感|ツルツル|밀랍|피부 질감|인형 같|wachshaut|wachsfigur|wachsartig|hautstruktur|pele de cera|pele artificial|pele plástica",
    light: "画质|质感|电影感|布光|打光|光线|光影|层次感|lighting|shadows|flat light|照明|陰影|ライティング|조명|명암|licht|beleuchtung|iluminação|sombras",
    image: "画质|写实|底图|生图|文生图|照片感|photoreal|image prompt|text to image|実写|画像生成|실사|이미지 생성|fotorealistisch|bildprompt|fotorrealismo|gerar imagem",
    identity: "角色一致性|换脸|变脸|脸变了|人物不一致|同一张脸|character consistency|face consistency|face changes|顔が変わる|キャラの一貫性|얼굴이 바뀜|일관성|gesicht wechselt|figurenkonsistenz|consistência de personagem|muda de rosto",
    quality: "画质|换脸|变脸|崩脸|脸崩|模糊|发糊|变糊|糊了|很糊|太糊|画面糊|视频糊|不清晰|失焦|blur|blurry|soft focus|face swap|face drift|face changes|ぼやけ|顔が変わる|画質|흐릿|흐려|얼굴이 바뀜|화질|unscharf|verschwommen|gesicht wechselt|desfocado|borrado|muda de rosto|baixa qualidade",
    board: "分镜|分鏡|故事板|镜头表|storyboard|shot list|shotlist|絵コンテ|ストーリーボード|콘티|스토리보드|스토리 보드|einstellungsliste|decupagem|roteiro visual",
    script: "剧本格式|剧本模板|screenplay|script format|脚本|대본|drehbuch|roteiro",
    pitch: "一句话卖点|故事梗概|logline|pitch",
    series: "长剧|长篇|大纲|outline|series",
    hook: "钩子|悬念|开场|hook|cliffhanger|つかみ|후크|einstieg|gancho",
    face: "人脸审核|真人脸|人脸被拦|face rules|face blocked|審査|심사|gesichtserkennung|bloqueio de rosto",
    reference: "素材|参考图|reference images|参照画像|참조 이미지|referenzbilder|imagens de referência",
    location: "场景一致性|环境|房间|location|background|背景|배경|kulisse|cenário",
    blocking: "场面调度|站位|穿帮|道具|blocking|continuity|立ち位置|동선|anschlussfehler|continuidade",
    camera: "运镜|镜头运动|推镜|转焦|拉远|camera movement|rack focus|カメラワーク|카메라 무빙|Kamerabewegung|movimento de câmera",
    motion: "图生视频|动作|image to video|motion|画像から動画|이미지 비디오|bild zu video|imagem para vídeo",
    generate: "试拍|试镜|生成视频|test shot|テスト撮影|테스트 촬영|probeaufnahme|teste de câmera",
    performance: "眼神|表演|脸僵|acting|expression|演技|연기|schauspiel|atuação",
    editing: "剪辑|音效|转场|音频|声音|editing|sound|audio|編集|편집|schnitt|edição",
    grade: "调色|色差|color grading|colour grading|カラーグレーディング|색보정|farbkorrektur|correção de cor",
    delivery: "成片|导出|交付|验收|delivery|final cut|export|納品|書き出し|납품|내보내기|abnahme|entrega",
    film: "弗曳哥|foyege|影片拆解|案例|视频教学|film breakdown|映像分析|영상 분석|filmanalyse|análise de filme",
    workflow: "流程|入门|新手|workflow|初心者|초보|einsteiger|iniciante",
    agent: "agent|智能体|エージェント|에이전트|agente",
    install: "安装|install|インストール|설치|instalação",
    model: "模型盲测|选模型|deepseek|flash|opus|gemini",
    cost: "预算|成本|费用|账单|cost|budget|費用|비용|kosten|custo",
    income: "赚钱|收益|变现|发行|monetization|income|収益|수익|einnahmen|receita",
  };
  const resources = {
    "/production-cost/": "成本计算器|预算|budget calculator|cost calculator|制作費|料金計算|제작비 계산기|Kostenrechner|calculadora de custos",
    "/shot-duration/": "时长计算器|镜头时长|shot duration calculator|timecode|尺計算|컷 길이 계산기|Zeitrechner|calculadora de duração",
    "/character-continuity/": "角色一致性|接戏|穿帮|character continuity checklist|つながり|연속성|Anschlussfehler|continuidade",
    "/video-models/": "模型对比|模型比较|视频模型对比|model comparison|compare models|モデル比較|모델 비교|Modellvergleich|comparar modelos",
    "/foyege/": "原片|本人教学|转焦|对比|comparison|Foyege|focus|Mise au point|フォーカス|초점|Schärfe|foco",
    "/vertical-drama-script/": "剧本模板|分镜模板|下载|script template|shot list|台本例|대본|Drehbuchvorlage|modelo de roteiro",
  };
  const normalize = value => value.normalize("NFKC").toLowerCase().normalize("NFD")
    .replace(/\p{M}/gu, "").normalize("NFC").replace(/[\p{P}\s]+/gu, " ").trim();

  const form = tree.querySelector(".pt-search");
  const input = form.querySelector("input");
  const count = form.querySelector(".pt-count");
  const empty = tree.querySelector(".pt-empty");
  const groups = [...tree.querySelectorAll(".pt-columns > section")].map(section => ({
    section,
    branches: [...section.querySelectorAll("details")].map(branch => {
      const step = normalize(branch.querySelector("summary").innerText);
      const rows = [...branch.querySelectorAll("li")].map(row => {
        const resource = row.dataset.i18nName && Object.keys(resources).find(
          suffix => row.querySelector("a").pathname.endsWith(suffix));
        const words = [aliases[row.dataset.topic], resources[resource], row.dataset.i18nName, row.dataset.terms]
          .filter(Boolean).join("|").split("|").filter(Boolean).map(normalize);
        const text = [step, normalize(row.textContent), ...words].join(" ");
        return { row, text, words };
      });
      return { branch, rows };
    }),
  }));
  const total = tree.querySelectorAll("li").length;
  let filtering = false;

  function filter() {
    const query = normalize(input.value);
    const terms = query.split(" ");
    let hits = 0;
    for (const group of groups) {
      const start = hits;
      for (const item of group.branches) {
        const before = hits;
        for (const { row, text, words } of item.rows) {
          // A full question can contain a short symptom even without spaces.
          row.hidden = !!query && !terms.every(term => text.includes(term))
            && !words.some(word => word.length > 1 && query.includes(word));
          if (!row.hidden) hits++;
        }
        if (!filtering && query) item.wasOpen = item.branch.open;
        item.branch.hidden = hits === before;
        if (query) item.branch.open = !item.branch.hidden;
        else if (filtering) item.branch.open = item.wasOpen;
      }
      group.section.hidden = start === hits;
    }
    filtering = !!query;
    count.textContent = filtering ? hits + " / " + total : "";
    empty.hidden = hits !== 0;
  }
  input.addEventListener("input", filter);
  form.addEventListener("submit", event => { event.preventDefault(); filter(); });
  form.addEventListener("reset", event => {
    event.preventDefault();
    input.value = "";
    filter();
    input.focus();
  });
  form.hidden = false;
  filter();
})();

// Opening an older shared link also discloses its parent section.
(() => {
  function disclose() {
    const target = document.getElementById(location.hash.slice(1));
    const section = target?.closest("details.more-routes");
    if (section && !section.open) {
      section.open = true;
      target.scrollIntoView();
    }
  }
  disclose();
  window.addEventListener("hashchange", disclose);
})();
