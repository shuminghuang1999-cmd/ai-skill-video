# ai-skill-video

一个 WorkBuddy / Claude Code / Codex 用的 **Skill**（也是可独立运行的模板工程）：每天把最火的 AI 技能或热点做成一条 45~55 秒的竖屏口播视频——本人音色克隆配音、1080×1920 逐帧 HTML 动画（结构固定、色系与动效轮换、可带演示画中画）、124 BPM 电子配乐、Codex 按主题设计的紫色霓虹 3D 封面（本人照片人物），外加视频号 / 小红书 / 抖音三平台发布文案。

## 产出

| 产物 | 规格 |
|---|---|
| 成片（带配乐） | 1080×1920 · 30fps · H.264 + AAC · 约 50 秒 · 5 个场景（钩子 / 找角度 / 拆解演示 / 落地 / CTA） |
| 成片（纯人声） | 同画面，无配乐，留给剪辑自配音乐 |
| 封面 | 1080×1440（3:4）· 紫色霓虹 3D 插画风 · 本人照片人物 · 标题由 Codex 设计排版 · 构图随主题变化 |
| 发布文案 | 视频号短标题 3 版 + 描述 + 话题；小红书标题 3 版 + 正文 + 标签；抖音短文案 |
| 归档 | `每日产出/<日期>/`：成片两版、封面、文案、脚本 / 画面 / 封面 JSON、字幕、时间线、画中画素材、封面 prompt、日报、build.log |

## 流水线

```
选题调研（三源并行）      写 3 份 JSON                  一键产出                              发布
GitHub + Hacker News  →  script.json（5 句口播）   →  克隆配音 → 时间线 → BGM → 逐帧渲染 →   →  三平台文案
+ Agent Reach 扩面        content.json（文案 +         成片两版 → Codex 封面（失败降级）→        发布前自检
  B 站 / YouTube / 小红书  theme/motion + pips）      归档
+ 外网时事热点资讯         cover.json（文字 + scene）
  Google News + 外媒 RSS
```

- **画面标准化逻辑不变**：五个场景与动画触发点固定，每期只换色系 `theme`（6 套）与动效 `motion`（4 套），`build_all.py` 未指定时按日期自动轮换；
- **画中画演示**：本期内容有实际动态输出时，用 `make_pip_sprite.py` 截单一风格连续片段做成雪碧图，`content.json` 写 `pips` 数组——钩子段（`hook` beat 3）6 段不同画风短样片 3×2 拼贴、从不同方向闪入（`enter:"pop"` + `fromX/fromY`，`exit:"shrink"`，同时 `hook.hideOrbit: true`）；场景 C（`teardown`）大画面逐镜——舞台正中 900×506 放示例画面，4 个镜头按口播节奏挂在 beat 0–3 硬切（`enter/exit:"cut"`，首镜 `zoom` 入、末镜 `zoom` 出），上方 `#rhythmCard` 节奏条随 beats 逐格点亮，末拍 `#cPanel` 上移 252px 居中浮出 `#frameCard` 框架卡；场景 B 不放画中画；两处素材不重复、逐帧播放（动画不是静帧）；
- **封面交给 Codex**：风格固定（紫色霓虹 3D + 本人照片人物），构图 / 道具 / 标题字体随 `cover.json` 的 `scene` 由 Codex 重新设计；`make_cover_ref.py`（Pillow 叠字）仅作降级；
- **每日第 0 步先核对 skill 版本**（工作目录 / skill 仓库 / 安装目录三处一致，`日报` 与汇报写 `vX.Y.Z @ commit`）；返工踩过的坑固化在 `08_每日流水线/踩坑与复盘.md`，每日跑完按「防复发自检」逐条打勾。

## 安装

```bash
git clone https://github.com/shuminghuang1999-cmd/ai-skill-video.git
cd ai-skill-video
cp 02_脚本/script.example.json 02_脚本/script.json
cp 04_画面/content.example.json 04_画面/content.json
cp 06_封面/cover.example.json 06_封面/cover.json
```

依赖：

- **Python 3.10+**：`pip install -r requirements.txt`（`torch` CPU 版即可；Apple Silicon / NVIDIA 按需）
- **ffmpeg / ffprobe** 在 PATH
- **Node 18+** 与 Playwright：`npm i playwright && npx playwright install chromium`（或在环境变量 `PLAYWRIGHT_PATH` 指向已有模块）
- **中文字体**：仅 Pillow 降级封面需要（`COVER_FONT` 指定任意中文粗体 .otf/.ttc）
- **Agent Reach（可选，用于调研扩面）**：`uv tool install https://github.com/Panniantong/Agent-Reach/releases/latest/download/agent-reach.zip && agent-reach setup`；小红书另需 `agent-reach add xiaohongshu` + `agent-reach login xiaohongshu`
- **Codex CLI（封面默认后端）**：装 Codex 桌面版并登录，或设置 `CODEX_BIN`；没有也能跑（自动降级 Pillow 并注明）
- **Qwen3-TTS 模型**：`Qwen/Qwen3-TTS-12Hz-0.6B-Base`（约 2.4G），用环境变量 `QWEN_TTS_MODEL_PATH` 指定本地目录或模型 id；跑 TTS 的 Python 用环境变量 `MINO_PY` 指定，或写到 `08_每日流水线/.python_path`（一行路径，已 gitignore）

## 你需要提供的三样个人素材（仓库里没有）

1. **本人声音**：`00_声纹档案/ref.wav` + 逐字稿 `00_声纹档案/ref.txt`（10~30 秒，单人干净人声）
2. **本人照片**：`06_封面/素材/portrait_ref.jpg`（清晰正脸，封面人物原型；可选再放 `参考封面.jpg` 作风格锚点）
3. **账号信息**：编辑 `00_账号与偏好.md`（账号名、签名、关注条、口吻）

## 使用

作为 Skill：把本目录放到 `~/.workbuddy/skills/`（或对应 Agent 的 skills 目录），对话里说「做一条今天的 AI 技能 / 热点视频」即可；`SKILL.md` 有完整流程。

手动跑：

```bash
python 08_每日流水线/fetch_trends.py                              # 1. 每日选题候选（三源：GitHub/HN + Agent Reach + 外网新闻；--no-news 可关新闻）
node 08_每日流水线/render_video.mjs --times 5,16,28,38,47         # 2. 预览 5 个场景版式
python 08_每日流水线/build_all.py --date 2026-12-23                # 3. 配音 + 渲染 + Codex 封面 + 归档
python 08_每日流水线/build_all.py --date 2026-12-23 --skip-tts     # 只改画面 / 封面时复用已有配音
python 08_每日流水线/make_pip_sprite.py --video demo.mp4 --out 04_画面/pips/out1.jpg \
  --start 0.8 --duration 2.09 --fps 14 --cols 6 --rows 3 --w 900 --h 506   # 做 C 段大画面雪碧图
```

- **色系与动效**：`content.json` 的 `theme` / `motion` 留空自动按日期轮换，详见 `04_画面/视觉主题与动效.md`；
- **画中画**：`content.json` 的 `pips` 数组（每项 `src / cols / rows / fps / label / scene / beat / offset / show / x / y / w / h / rotate / enter / exit / fromX / fromY / inDur / outDur`；旧的单个 `pip` 仍兼容），C 段大画面统一 `x:90, y:707, w:900, h:506`，位置/时机/动效见 `04_画面/视觉主题与动效.md` §3；没有动态素材就不配；
- **封面**：`cover.json` 写 `small / big / pill / scene`，Codex 按 `scene` 重设计构图与标题；风格固定、人物一律本人照片，详见 `06_封面/封面底图提示词.md`。

## 目录

```
SKILL.md                  Skill 入口（给 Agent 看的流程）
README.md
00_账号与偏好.md           账号 / 口吻 / 交付约定（自己改）
00_声纹档案/               放 ref.wav + ref.txt（git 忽略）
02_脚本/                   script.example.json → script.json（5 句口播 + 字幕 beats）
03_配音/                   lines/（克隆配音）、narration.wav、bgm.wav、timeline.json、字幕.srt
04_画面/                   index.html（数据驱动动画页，含色系/动效/画中画）、
                           content.example.json → content.json、视觉主题与动效.md、pips/（画中画雪碧图）
05_成片/                   带配乐 / 纯人声成片
06_封面/                   cover.example.json → cover.json、make_cover_codex.py、make_cover_ref.py、
                           封面底图提示词.md、素材/
07_发布文案/               发布文案.example.md → 发布文案.md
08_每日流水线/             fetch_trends.py、build_all.py、make_cover_codex.py、make_pip_sprite.py、
                           tts_clone.py、assemble_audio.py、make_bgm.py、write_content_js.py、
                           render_video.mjs、每日任务说明.md、踩坑与复盘.md
每日调研/                   <日期>_候选.md
每日产出/                   <日期>/ 归档
```

## 定制

- **换口播骨架 / 字幕规则**：改 `02_脚本/script.json` 的 5 句 tts 与 beats（规则见 `08_每日流水线/每日任务说明.md`）
- **换画面字段 / 文案**：改 `04_画面/content.json`（页面 `index.html` 读取 `content.js` 自动填充）
- **换色系 / 动效**：改 `content.json` 的 `theme` / `motion`，或调 `index.html` 里的 `THEMES` / `MOTIONS`
- **换封面标题 / 构图**：改 `06_封面/cover.json`（`small` / `big` / `pill` / `scene`）
- **换配乐**：改 `08_每日流水线/make_bgm.py` 的 `BPM` 与和弦进行后重跑
- **换调研关键词**：改 `08_每日流水线/fetch_trends.py` 顶部的 `BILI_QUERIES` / `YT_QUERIES` / `XHS_QUERIES`、GitHub 查询词，以及外网新闻的 `NEWS_GNEWS`（Google News RSS 检索式）与 `NEWS_FEEDS`（科技外媒 RSS）

## 合规与边界

- 克隆音色仅用于**本人**声音，需本人授权；封面人物仅用**本人**照片做参考，不用明星 / 博主 / 他人照片；画中画只用官方公开演示或自己实测素材并注明来源。
- 不伪造数据：仓库 Stars、License、热榜名次以仓库页当下为准；画面里标「示意」的内容不要当真实统计；成片文案里不写具体数字时要标 `[需核验]`。
- 发布文案不用绝对化用语（最 / 第一 / 唯一 / 100%），不导流站外，统一「评论区扣关键词」。
- 生成式内容发布时请遵守平台规则，必要时勾选「AI 生成」声明。

## License

MIT © 2026 Mino（AI养成版）
