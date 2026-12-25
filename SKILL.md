---
name: ai-skill-video
description: >
  AI 技能 / 热点同款竖屏口播视频生产工作流：每日三源并行调研（① GitHub + Hacker News 原有抓取；
  ② Agent Reach 做 B 站 / YouTube / 小红书站外扩面；③ 外网时事热点 · 资讯新闻：Google News RSS 搜索 +
  The Verge / TechCrunch / Ars Technica / Wired / BBC / MIT Tech Review / NYT / Techmeme 等科技外媒 RSS），
  不要只扒 GitHub skill 仓库，找有热度的选题，选题不限于技能分享（工具、热点事件、爆款玩法、自媒体选题都可以），
  按「强钩子→找角度→拆解演示→落地→评论区钩子」五段写口播脚本，用本人声纹克隆配音，
  用 1080×1920 HTML 动画页逐帧渲染成片（124 BPM 配乐 + 纯人声两版；画面结构固定，只轮换色系 theme 与动效 motion，
  有实际动态输出时用雪碧图画中画演示——钩子段 6 种不同画风短样片从不同方向闪入、
  C 段结构为「节奏条 + 舞台正中的大画面 + 框架卡」：示例画面 900×506 放大到舞台正中，按口播节奏逐镜切换（cut），
  章节节奏条同步点亮，末拍整块面板上移居中浮出框架卡；画面不跳来跳去，口播文案按镜头时长写字数对齐画面；两处素材不重复），封面交给 Codex 按当期主题重设计（风格固定、人物一律本人照片），
  并产出视频号 / 小红书 / 抖音发布文案与归档目录。每日开工先确认所用 skill 是最新版本（本地 / 仓库 / 安装目录三处一致），
  返工踩过的坑固化在 `08_每日流水线/踩坑与复盘.md` 每日自检。
  触发词：AI 技能同款视频、每日 AI 热点视频、口播短视频自动化、克隆音色配音、逐帧 HTML 动画成片、
  霓虹封面、Codex 封面、Agent Reach 找选题、外网时事热点资讯、每日自动产出视频、做一条 AI 技能分享视频。
metadata:
  version: "1.5.1"
  homepage: https://github.com/shuminghuang1999-cmd/ai-skill-video
---

# AI 技能 / 热点同款竖屏口播视频

一条从选题到发布文案的竖屏短视频流水线，输出 1080×1920 / 30fps / 约 45~55 秒成片 + 3:4 封面 + 三平台文案。

## 何时用

- 要每天产出一条「AI 技能 / 热点」类竖屏口播视频（同款爆款结构）
- 要用**本人音色**配音（Qwen3-TTS 零样本克隆）、**本人照片**生成封面人物
- 要一套可复用的流水线：选题调研 → 脚本 → 配音 → 画面 → 配乐 → 封面 → 文案 → 归档

## 首次准备

把本仓库复制成你的工作目录（下称 `ROOT`，目录名随意，保持内部结构不变），然后：

1. **账号信息**：编辑 `00_账号与偏好.md`（账号名、底部签名、关注条、口播骨架、合规口径）。
2. **本人音色**：把你的参考音频放到 `00_声纹档案/ref.wav`（10~30 秒、单人、清晰普通话），逐字稿存 `00_声纹档案/ref.txt`；也可以写进 `00_声纹档案/voice_profile.json` 的 `ref_audio` / `ref_text`（相对 `00_声纹档案/`）。
3. **本人照片**：把一张清晰正脸照放到 `06_封面/素材/portrait_ref.jpg`（不随仓库分发，自己放；不要用明星 / 博主照片）。可选：`06_封面/素材/参考封面.jpg`（风格锚点）、`封面底图_霓虹紫.jpg`（已带）。
4. **环境**（见 `README.md`）：Python 3.10+（`qwen-tts`、`torch` CPU、`numpy`、`soundfile`、`Pillow`）、`ffmpeg/ffprobe`、Node 18+ 且能 `require('playwright')` 并装好 Chromium；可选：Agent Reach（`agent-reach setup`）、Codex CLI（封面交给 Codex，没有就自动降级 Pillow）。
5. **把示例复制成当日输入**：
   ```bash
   cp 02_脚本/script.example.json 02_脚本/script.json
   cp 04_画面/content.example.json 04_画面/content.json
   cp 06_封面/cover.example.json 06_封面/cover.json
   ```

环境变量（可选）：`MINO_PY`（跑 TTS 的 Python，含 qwen-tts；也可写到 `08_每日流水线/.python_path`，一行路径、已 gitignore）、`QWEN_TTS_MODEL_PATH`（本地模型目录或模型 id）、`PLAYWRIGHT_PATH`（playwright 模块路径）、`COVER_FONT`（Pillow 降级封面的中文粗体字体路径）、`CODEX_BIN`（Codex 可执行文件路径）。

## 每日流程（详细规范见 `08_每日流水线/每日任务说明.md`）

### 0) 确认 skill 是最新（每日必做，约 1 分钟）

每日动作 = 用本 skill 产出当天的**视频 + 封面 + 发布文案**。开工前先核对三处副本：工作目录 `ROOT`、skill 仓库（若本地并存，如 `ROOT` 同级的 `ai-skill-video-skill/`）、安装目录 `~/.workbuddy/skills/ai-skill-video/`。

```bash
# ① 已安装 skill 的版本
grep -m1 'version:' ~/.workbuddy/skills/ai-skill-video/SKILL.md
# ② 仓库是否有比本地新的提交（本地并存仓库时）
git -C ../ai-skill-video-skill fetch origin --quiet
git -C ../ai-skill-video-skill log --oneline -1 HEAD
git -C ../ai-skill-video-skill log --oneline -1 origin/main
# ③ 关键脚本 / 页面 / 文档是否一致（列出有差异的）
for f in 04_画面/index.html 08_每日流水线/build_all.py 08_每日流水线/fetch_trends.py 08_每日流水线/make_pip_sprite.py 08_每日流水线/make_cover_codex.py 08_每日流水线/assemble_audio.py 08_每日流水线/tts_clone.py 08_每日流水线/make_bgm.py 08_每日流水线/render_video.mjs 08_每日流水线/write_content_js.py 08_每日流水线/每日任务说明.md 08_每日流水线/踩坑与复盘.md; do diff -q "$f" "../ai-skill-video-skill/$f" >/dev/null 2>&1 || echo "DIFF $f"; done
```

- 远端更新 → `git pull --ff-only`，把仓库的 `SKILL.md / README.md / 04_画面/{index.html,content.example.json,视觉主题与动效.md} / 06_封面/{cover.example.json,封面底图提示词.md,make_cover_ref.py} / 08_每日流水线/*` 覆盖到工作目录与安装目录（**保留** `00_声纹档案/`、`06_封面/素材/`、当期 `script.json / content.json / cover.json`、`每日产出/`）；
- 工作目录有 `DIFF`：仓库新 → 以仓库为准覆盖；工作目录刚改规则 → 按 `踩坑与复盘.md` §四 当天同步仓库、`commit & push`、覆盖安装目录、更新每日自动任务 prompt；
- 三处一致 → 直接开工；
- **日报 / 汇报必须写**：`skill 版本：vX.Y.Z @ <commit>`；当天更新过写「从 vA → vB」。

### 1) 选题调研（三源并行，不互相替代）

```bash
python 08_每日流水线/fetch_trends.py
```

输出 `每日调研/<日期>_候选.md`，分三部分：

- **一、原有每日抓取（保留为主渠道）**：GitHub Search API（新仓库 · Agent Skills / 新仓库 · AI Agent 工具 / 近期高热 · 通用 Agent / 近期高热 · AI Agent）+ Hacker News 近 48 小时高热；
- **二、扩面 · Agent Reach**（本地只读 CLI，v1.6.3+）：B 站搜索 5 词、YouTube 搜索 4 词、小红书 3 词（需本人 `agent-reach add xiaohongshu` + `agent-reach login xiaohongshu`；装好后自动纳入，`--no-xhs` 可关；未装时脚本只提示不报错）。抖音 / 视频号开源版不支持；
- **三、外网时事热点 · 资讯新闻（不要只扒 GitHub skill 仓库）**：Google News RSS 搜索（AI 视频 / AI Agent / AI 创作 / 中文 AI，近 7 天，可用 `--news-days` 调）+ 8 家科技外媒 RSS（Techmeme、The Verge AI、TechCrunch AI、Ars Technica、Wired AI、BBC Technology、MIT Tech Review、NYT Technology）。`--no-news` 可关、`--news-timeout` 调单源超时。**每天先看外网时事热点资讯新闻再定题**：新闻里的新模型 / 新工具 / 新玩法 / 事件，比 skill 仓库更容易做出时效性选题。

某通道报错 / 限流只记下提示继续用其余结果；再用 WebSearch 补搜。

- **选题不限于 AI 技能分享**：AI 技能 / 工具、热点事件、爆款玩法、自媒体选题都可以做；
- 选题标准（三条都满足）：① 有 GitHub 仓库，或有可核实的公开来源 / 原视频 / 页面 / 外媒报道；② 对自媒体 / 内容创作 / AI 使用有直接场景；③ 近一周有真实热度；
- 复核：`agent-reach bilibili read <链接>`、`agent-reach youtube read <链接>`、`agent-reach github read owner/repo` 或打开仓库页 / 新闻原文；Stars / License / 播放以页面当下为准，写进内容标 `[需核验]`。

### 2) 写三份 JSON

- `02_脚本/script.json`：5 句骨架 `L1 hook → L2 research → L3 teardown → L4 install → L5 cta`（热点选题也按这五段改写）；每句 `tts`（单句 ≤ 约 55 字）+ `beats`（每屏字幕 `|` 换行，每行 ≤ 11 全角字，`hl` 是 `text` 里的原样子串）。场景 A ≥ 5 条 beats、B/D ≥ 4 条、C ≥ 5 条（4 个镜头拍 + 收尾拍「跟分镜表全对得上」）、L5 ≥ 2 条。
- `04_画面/content.json`：5 个场景的全部画面文案与数字（字段与字数上限见任务说明 §2.2，超长会顶出卡片）。非技能主题可用可选字段 `hook.kicker`（来源前缀，如 `全网热议 · `）、`hook.trend`（写空串隐藏该行）、`research.label` / `install.head` / `cta.head`。
- **全片只讲同一支片**：B 是「说一句话 → 锁定画风 → 排分镜表」的接单过程（界面示意），C 是「照这张分镜表逐镜跑出来的成片」（大画面 + 节奏条 + 框架卡）；两段的主题、画风、分镜 / 字幕 / 可拍框架要互相对得上，不要 B 讲画风 A、C 换成无关示例。**L2 分镜表直接接 C 段，C 段口播开头不要写「实际成片怎么样？看这段」之类的过渡句**——L3 第一拍直接点名示例片段（如「看这段：雪原天线」）。
- `06_封面/cover.json`：`small`（≤5 全角）、`big`（≤5 全角字宽）、`pill`（≤26 字符）、`scene`（本期主题 / 道具 / 避雷，必写，驱动 Codex 换构图）、可选 `base`（Pillow 降级用底图）。

**画面只换色系与动效，结构不动**（见 `04_画面/视觉主题与动效.md`）：

- `content.json` 写 `"theme"`：`purple`（霓虹紫）/ `ocean`（深海蓝）/ `emerald`（电子绿）/ `sunset`（落日橙）/ `rose`（莓果粉）/ `ice`（冰川青）；
- `"motion"`：`default`（标准）/ `pulse`（律动）/ `glide`（平滑）/ `kinetic`（轻快）；
- 留空时 `build_all.py` 按日期序数自动轮换并回写；无论自动还是手填，**与上一期不同**（≥ 隔天换）。

**画中画演示（可选，动画不是静帧；钩子多风格闪入 + 案例放大收缩）**：本期内容涉及可展示的**实际动态输出**（动画 / 视频 / 网页交互等）时，用 `make_pip_sprite.py` 从官方演示或自己实测片段截**单一风格、连续无拼接**的片段（1.0~1.3s、12~16 帧，起止帧无转场/黑边/分屏）做成雪碧图放 `04_画面/pips/`，在 `content.json` 写 `"pips"` 数组（旧的单个 `"pip"` 对象仍兼容）：

```json
"pips": [
  {"src": "pips/styleA_sheet.jpg", "cols": 8, "rows": 2, "fps": 12, "label": "3D 室内",
   "scene": "hook", "beat": 3, "offset": 0.36, "show": 1.28,
   "x": 394, "y": 1262, "w": 292, "h": 164, "rotate": 1.2,
   "enter": "pop", "exit": "shrink", "inDur": 0.24, "outDur": 0.20, "fromX": 0, "fromY": -220},
  {"src": "pips/out1_antenna_sheet.jpg", "cols": 8, "rows": 2, "fps": 12, "label": "成片 01 · 雪原天线",
   "scene": "teardown", "beat": 0, "offset": 0.02, "show": 1.50,
   "x": 90, "y": 707, "w": 900, "h": 506, "rotate": 0,
   "enter": "zoom", "exit": "cut", "inDur": 0.42, "outDur": 0.12},
  {"src": "pips/out2_control_sheet.jpg", "cols": 7, "rows": 2, "fps": 12, "label": "成片 02 · 控制室亮屏",
   "scene": "teardown", "beat": 1, "offset": 0.0, "show": 1.10,
   "x": 90, "y": 707, "w": 900, "h": 506, "rotate": 0,
   "enter": "cut", "exit": "cut", "inDur": 0.12, "outDur": 0.12}
]
```

```bash
python 08_每日流水线/make_pip_sprite.py --video demo.mp4 --out 04_画面/pips/styleA.jpg \
  --start 9.75 --duration 1.333 --fps 12 --cols 8 --rows 2 --w 292 --h 164 --crop 1306:720:54:160
python 08_每日流水线/make_pip_sprite.py --video demo.mp4 --out 04_画面/pips/out1_antenna.jpg \
  --start 0.8 --duration 2.09 --fps 14 --cols 6 --rows 3 --w 900 --h 506 --crop 1920:1080:0:0
```

- **① 钩子段（`hook` beat 3，约 7.6–10.3s）多风格闪入**：6 段**不同画风**短样片，3×2 拼贴（`x=86/394/702, y=1262/1434, 292×164`，在 stats 下、banner 上的空白带），`offset` 0.08/0.36/0.64/0.92/1.20/1.48 错峰，`enter:"pop"` + `fromX/fromY` 各自不同方向闪进来（如 -260,-150 / 0,-220 / 280,-140 / -280,150 / 0,230 / 280,160），`exit:"shrink"`；同时 `content.json` 写 `"hook": {"hideOrbit": true}` 隐藏平台标签。六段互不相同、不用 C 主打片；凑不齐 6 段就用 4 段，不重复。
- **② 场景 C（`teardown`）大画面逐镜 + 节奏条 + 框架卡（v1.5 起）**：C 段画面结构为 mhead → 留白（`.cSpacer` 540px，放舞台正中的大画面）→ `#cPanel`（上：`#rhythmCard` 章节节奏条 4 格 `.rLine`；下：`#frameCard` 可拍框架卡）→ dock。4 个示例镜头统一 `x=90, y=707, w=900, h=506, rotate:0`（1080×1920 舞台正中 (540,960)，`w>=700` 自动加 `.pipBox.big`），每个挂一个 `teardown` beat，`offset` 0、`show` = 该 beat 时长（末镜略短，收尾前完成 zoom 收缩），镜间 `enter:"cut"` / `exit:"cut"` 硬切、每镜从 0 帧起播（不循环、不拼接；采样的 fps 高于播放的 fps:12 即慢放）；首镜 `enter:"zoom"`、末镜 `exit:"zoom"`。`content.json` 的 `teardown` 写 `stageTag / vmTitle / vmMeta / subTimestamps(4 个) / subs(4 条，与分镜表同序，用于节奏条) / steps(4 个，框架卡) / dock`，不再有 `link`。节奏条第 i 格在 `L3.beats[i].start` 点亮并保持；末拍 `#frameCard` 浮出、`#cPanel` 整体上移 252px 居中，大画面此时已收完——L3 口播就把 4 个镜头依次点名，再落到「跟分镜表全对得上」。**节奏以拍为单位、口播跟着画面对上（v1.5.1）**：先定 4 个连续镜头的时长，再按口播语速（约 4.6~5.2 字/秒：1.0s≈5 字、1.3s≈6~7 字、3.0s≈14 字）写 L3 每拍文案；配完音核对 `|拍长 − 镜头 show| ≤ 0.15s`，偏长 / 偏短就改这一拍口播字数或换更长 / 更短的连续素材、只重配 L3；**画面不跳来跳去**——一镜一拍，只在拍边界整镜原位 `cut`，镜内不切、不挪、不缩放，不加旋转 / 位移 / 弹跳，不靠循环 / 倒放 / 变速凑时长。
- **场景 B（约 16s）不放画中画**：会和「锁定 XX 画风」字幕对不上，B 只留界面示意（来源卡/分镜表）。
- 其它参数：`enter` = slide/pop/zoom/cut，`exit` = fade/shrink/zoom/cut，`fromX/fromY` 入前偏移，`inDur/outDur` 秒；`cols×rows` 必须等于真实帧数、`show` ≤ 帧数/fps、末格不是黑格；位置见 `04_画面/视觉主题与动效.md` §3。
- 没有动态素材就不配 `pips`，不要拿静帧硬当演示。

### 3) 封面交给 Codex

**封面默认由 Codex 出**（`build_all.py` 自动调 `08_每日流水线/make_cover_codex.py`，也可单独 `python 08_每日流水线/make_cover_codex.py --date YYYY-MM-DD`，约 3~10 分钟）：

- 参考图顺序固定：图 1 `06_封面/素材/portrait_ref.jpg`（本人照片，人物原型）→ 图 2 `06_封面/素材/参考封面.jpg`（风格锚点，可选）→ 图 3 `06_封面/素材/封面底图_霓虹紫.jpg`（同风格底图，可选）；
- **风格固定**：紫色霓虹 3D 插画 + 右侧或中右人物 + 左侧发光屏 / 道具 + 底部小字 / 大字 + 胶囊副标；人物一律用本人照片；除 `cover.json` 三行文案外无其他文字 / logo；
- **画面结构、道具、版式随 `scene` 变化**，不再每期固定「抱电脑指平板」；标题字体 / 排版 / 质感由 Codex 设计（避免生硬粗描边、廉价渐变）；
- 产物：`06_封面/封面_同款霓虹_1080x1440.png` + `封面_<日期>_1080x1440.png`，提示词存 `codex_cover_prompt_<日期>.txt`，日志 `codex_cover_<日期>.log`；旧封面自动备份为 `.prev.png`；
- 出图后必须**打开看图验收**（1080×1440、人物神似本人、三行文案逐字正确无裁切、无多余文字、结构与上期不同）；不合格改 `scene` 重跑一次；Codex 不可用或两次仍不合格才降级 `make_cover_ref.py`（`--cover-backend pillow`），并在汇报注明「本次为 Pillow 备用方案」。

### 4) 预览 → 一键产出

```bash
# 先快速看版式（只出预览图，几秒；带画中画时加看其时间点）
node 08_每日流水线/render_video.mjs --times 5,16,28,38,47
# 再跑全流程（配音 5 句 CPU 约 8~10 分钟 + 渲染 1080×1920 约 4 分钟 + Codex 封面）
python 08_每日流水线/build_all.py --date YYYY-MM-DD
```

`build_all.py` 依次：补全 theme/motion → 写 `content.js` → 克隆配音 → 时间线 / 字幕 → 124 BPM BGM → 逐帧渲染带配乐成片 → 纯人声版 → Codex 封面（失败降级 Pillow）→ 归档到 `每日产出/<日期>/`（含 `pips/`、`codex_cover_prompt_<日期>.txt`、`封面_<日期>_1080x1440.png`、`日报.md`）。

- `--skip-tts` 复用已生成的 `03_配音/lines/*.wav`（只改画面 / 封面时用）；
- `--skip-cover` 沿用已有封面不重出；
- `--cover-backend pillow` 强制用降级脚本。

### 5) 验收（都过才算完）

1. `_preview_*.jpg`：字幕不超框、卡片文字不截断、英文 / 数字不顶边、画中画不挡关键文字；
2. 成片 `ffprobe`：45~55s、1080×1920、30fps、h264 + aac；
3. 抽首 / 中 / 尾 + 钩子段闪入中段（约 9.0~9.3s）与 C 段各镜（换镜时点前后各抽一帧 + 末拍面板上移后一帧）：账号名、关注条完整；钩子块画风各不相同、不压文字/标签；C 段大画面在舞台正中（x=90–990、y=707–1213 一带，zoom 回弹峰值不越界、不压 mhead / 节奏条 / dock）、相邻两帧画面有变化（动画不是静帧）、换镜时点与 `L3.beats` 一一对应（`|拍长 − 镜头 show| ≤ 0.15s`，画面只在拍边界原切换镜）、节奏条逐格点亮、末拍框架卡浮出且不压 dock；C 段不是钩子里出现过的同一段画面；
4. 封面：1080×1440、人物神似本人照片、三行文案逐字正确无裁切、无多余文字 / logo、结构与上期不同；
5. `content.json` 的 `theme` / `motion` 已写入且与上期不同；`日报.md` 写明色系 / 动效 / 封面后端 / 画中画来源 / **skill 版本（vX.Y.Z @ commit）**；
6. 对照 `08_每日流水线/踩坑与复盘.md` §三「每日防复发自检」逐条打勾；踩到新坑当天补进该文件（现象 → 根因 → 规则）。

### 6) 发布文案

按 `07_发布文案/发布文案.example.md` 的固定结构写 `07_发布文案/发布文案.md`：视频号（短标题 3 版 ≤16 字 + 描述 + 话题 + 置顶评论）、小红书（标题 3 版 ≤20 字 + 正文 + 标签）、抖音（≤55 字文案 + 话题），末尾附发布前自检表。

## 踩坑复盘（v1.4.0 起固化，v1.4.1 补充，v1.4.2 更新 C 段演示默认，v1.5.0 改为 C 段大画面逐镜 + 调研加外网新闻，v1.5.1 定 C 段节奏对齐规则，完整表见 `08_每日流水线/踩坑与复盘.md`）

| 坑 | 固化规则 |
|---|---|
| 画中画压卡 / 跨风格拼接 / 截到转场 | 只落空白带或舞台正中留白；单一风格连续段；起止帧逐张看；重截干净段（`cols×rows`=真实帧数、末格非黑格） |
| 画中画与所在 beat 文案不符 | 挂在功能语义对应的 beat：钩子 `hook` beat 3 = 6 段画风闪入；C `teardown` 4 镜各挂 beat 0–3；**B 段不放** |
| B 段「锁定 XX 画风」配了别的画风样片 | 全片只讲同一支片，B 接单 ↔ C 输出/拆解 主题、画风、分镜对齐 |
| L2→L3 之间夹过渡句（「实际成片怎么样？看这段」） | 分镜表直接接 C 段，L3 第一拍点名示例镜头（「看这段：雪原天线」），删掉过渡句、配音与 beats 一起重排 |
| 钩子拼贴与平台标签叠字 | 钩子有拼贴时 `hook.hideOrbit: true`（必要时 `orbit: []`） |
| 演示一闪而过看不清 / 只在边角小窗 | C 段大画面 900×506 占舞台正中，按 L3 拆 5 拍逐镜（4 镜各 1.1–3.1s）、节奏条同步点亮；末拍面板上移 252px 居中让框架卡浮出，不靠循环凑时长 |
| C 段画面跳来跳去 / 靠变速循环凑时长 | 先定镜头时长再按字数写该拍口播；配完音核对 `\|拍长 − show\| ≤ 0.15s`，偏差改口播字数或换连续素材（只重配 L3）；一镜一拍、只在拍边界原位 `cut`，镜内不切不挪不转不弹，不循环不倒放不变速 |
| 重配后片长异常（56s+） | `assemble_audio.py` 已改 50ms 窗相对峰值 9% 阈值 + 前后 120ms 余量；时长异常先查首尾静音 |
| 自动任务覆盖了上一期同名配音 | 重配旧期先备份当期工作文件；单句改动用 `tts_clone.py --only L2,L3`；归档以 `每日产出/<日期>/` 为准 |
| 封面跑失败没落盘 / 只能用降级 | 出图必须打开文件验收；失败改 `scene` 重跑一次；仍失败才降级 Pillow 并注明 `pillow-fallback`；长任务别锁屏休眠 |
| `--times` 预览以为跑了其实没落盘 | 跑完 `ls _preview_*.jpg` 逐张看再渲染；成片 `ffprobe` + 抽帧复核 |
| 工作目录 / 仓库 / 安装目录三处不同步 | 每日第 0 步核对版本；改规则当天同步仓库、`push`、覆盖安装目录、更新自动任务 prompt |
| 每天只扒 GitHub skill 仓库，错过外网热点 | `fetch_trends.py` 三源并行：GitHub+HH、Agent Reach、Google News RSS + 外媒 RSS（`--no-news` 可关）；选题先看外网时事热点再定题 |

## 红线

- 只用本人的声音与照片，不用别人的音色 / 明星 / 博主照片；画中画只用官方公开演示或自己实测素材并注明来源；
- 不伪造平台数据（播放量、点赞、Stars、热榜名次），仓库数字以仓库页为准；画面里的「示意图 / 示例」字样不要删；
- 文案不用绝对化用语（最 / 第一 / 唯一 / 100%），导流只在站内评论区引导；
- 封面默认必须走 Codex，不把 Pillow 固定字体方案当默认；画中画不做静帧，钩子各段不重复且不用 C 段四镜素材，C 段四镜各不重复；
- 不编造用户或平台提供方的数据；缺失就标 `[需核验]` 或 `[需本人提供]`；
- 不跳过每日第 0 步的 skill 版本确认；不把旧版脚本 / 旧规则当成最新版跑一天的成片。
