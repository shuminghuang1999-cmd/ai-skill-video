# ai-skill-video

一个 WorkBuddy / Claude Code / Codex 用的 **Skill**（也是可独立运行的模板工程）：每天把最火的 AI 技能做成一条 45~55 秒的竖屏口播视频——本人音色克隆配音、1080×1920 逐帧 HTML 动画、124 BPM 电子配乐、本人照片参考的紫色霓虹 3D 封面，外加视频号 / 小红书 / 抖音三平台发布文案。

## 产出

| 产物 | 规格 |
|---|---|
| 成片（带配乐） | 1080×1920 · 30fps · H.264 + AAC · 约 50 秒 · 5 个场景（钩子 / 找选题 / 拆爆款 / 安装 / CTA） |
| 成片（纯人声） | 同画面，无配乐，留给剪辑自配音乐 |
| 封面 | 1080×1440（3:4）· 紫色霓虹 3D 插画风 · 底部大字 + 胶囊副标 |
| 发布文案 | 视频号短标题 3 版 + 描述 + 话题；小红书标题 3 版 + 正文 + 标签；抖音短文案 |
| 归档 | `每日产出/<日期>/`：成片两版、封面、文案、脚本 / 画面 / 封面 JSON、字幕、时间线、build.log |

## 流水线

```
选题调研            写 3 份 JSON            一键产出                        发布
Agent Reach  →  script.json / content.json  →  克隆配音 → 时间线 → BGM →   →  三平台文案
B 站 / YouTube    cover.json（本人照片底图）    逐帧渲染 → 成片两版 → 封面      发布前自检
GitHub / HN
```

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
- **中文字体**：Noto Sans SC Bold（或用 `COVER_FONT` 指定任意中文粗体 .otf/.ttc）
- **Agent Reach（可选，用于每日调研）**：`uv tool install https://github.com/Panniantong/Agent-Reach/releases/latest/download/agent-reach.zip && agent-reach setup`
- **Qwen3-TTS 模型**：`Qwen/Qwen3-TTS-12Hz-0.6B-Base`（约 2.4G），用环境变量 `QWEN_TTS_MODEL_PATH` 指定本地目录或模型 id

## 你需要提供的三样个人素材（仓库里没有）

1. **本人声音**：`00_声纹档案/ref.wav` + 逐字稿 `00_声纹档案/ref.txt`（10~30 秒，单人干净人声）
2. **本人照片**：`06_封面/素材/portrait_ref.jpg`（清晰正脸，用来生成封面人物）
3. **账号信息**：编辑 `00_账号与偏好.md`（账号名、签名、关注条、口吻）

## 使用

作为 Skill：把本目录放到 `~/.workbuddy/skills/`（或对应 Agent 的 skills 目录），对话里说「做一条今天的 AI 技能视频」即可；`SKILL.md` 有完整流程。

手动跑：

```bash
python 08_每日流水线/fetch_trends.py                              # 1. 每日选题候选
node 08_每日流水线/render_video.mjs --times 5,16,28,38,47         # 2. 预览 5 个场景版式
python 08_每日流水线/build_all.py --date 2026-12-23                # 3. 配音 + 渲染 + 封面 + 归档
```

封面人物**必须用本人照片生成**：先让 ImageGen 以 `portrait_ref.jpg`（图 1）和 `封面底图_霓虹紫.jpg`（图 2）生成当日无文字 3:4 底图，再把路径写进 `cover.json` 的 `base`；提示词模板在 `06_封面/封面底图提示词.md`。

## 目录

```
SKILL.md                  Skill 入口（给 Agent 看的流程）
README.md
00_账号与偏好.md           账号 / 口吻 / 交付约定（自己改）
00_声纹档案/               放 ref.wav + ref.txt（git 忽略）
02_脚本/                   script.example.json → script.json（5 句口播 + 字幕 beats）
03_配音/                   lines/（克隆配音）、narration.wav、bgm.wav、timeline.json、字幕.srt
04_画面/                   index.html（数据驱动动画页）、content.example.json → content.json
05_成片/                   带配乐 / 纯人声成片
06_封面/                   cover.example.json → cover.json、make_cover_ref.py、封面底图提示词.md、素材/
07_发布文案/               发布文案.example.md → 发布文案.md
08_每日流水线/             fetch_trends.py、build_all.py、tts_clone.py、assemble_audio.py、
                           make_bgm.py、write_content_js.py、render_video.mjs、每日任务说明.md
每日调研/                   <日期>_候选.md
每日产出/                   <日期>/ 归档
```

## 定制

- **换口播骨架 / 字幕规则**：改 `02_脚本/script.json` 的 5 句 tts 与 beats（规则见 `08_每日流水线/每日任务说明.md`）
- **换画面字段 / 文案**：改 `04_画面/content.json`（页面 `index.html` 读取 `content.js` 自动填充）
- **换封面标题**：改 `06_封面/cover.json`（`small` / `big` / `pill` / `base`）
- **换配乐**：改 `08_每日流水线/make_bgm.py` 的 `BPM` 与和弦进行后重跑
- **换调研关键词**：改 `08_每日流水线/fetch_trends.py` 顶部的 `BILI_QUERIES` / `YT_QUERIES`

## 合规与边界

- 克隆音色仅用于**本人**声音，需本人授权；封面人物仅用**本人**照片做参考，不用明星 / 博主 / 他人照片。
- 不伪造数据：仓库 Stars、License、热榜名次以仓库页当下为准；画面里标「示意」的内容不要当真实统计；成片文案里不写具体数字时要标 `[需核验]`。
- 发布文案不用绝对化用语（最 / 第一 / 唯一 / 100%），不导流站外，统一「评论区扣关键词」。
- 生成式内容发布时请遵守平台规则，必要时勾选「AI 生成」声明。

## License

MIT © 2026 Mino（AI养成版）
