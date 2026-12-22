---
name: ai-skill-video
description: >
  AI 技能同款竖屏口播视频生产工作流：每日用 Agent Reach 抓 B 站 / YouTube / GitHub 找最火的 AI 技能选题，
  按「强钩子→找选题→拆爆款→安装→评论区钩子」五段写口播脚本，用本人声纹克隆配音，
  用 1080×1920 HTML 动画页逐帧渲染成片（124 BPM 配乐 + 纯人声两版），
  以本人照片为参考生成紫色霓虹 3D 封面，并产出视频号 / 小红书 / 抖音发布文案与归档目录。
  触发词：AI 技能同款视频、每日 AI 技能视频、口播短视频自动化、克隆音色配音、逐帧 HTML 动画成片、
  霓虹封面、Agent Reach 找选题、每日自动产出视频、做一条 AI 技能分享视频。
metadata:
  version: "1.0.0"
  homepage: https://github.com/shuminghuang1999-cmd/ai-skill-video
---

# AI 技能同款竖屏口播视频

一条从选题到发布文案的竖屏短视频流水线，输出 1080×1920 / 30fps / 约 45~55 秒成片 + 3:4 封面 + 三平台文案。

## 何时用

- 要每天产出一条「AI 技能分享」类竖屏口播视频（同款爆款结构）
- 要用**本人音色**配音（Qwen3-TTS 零样本克隆）、**本人照片**生成封面人物
- 要一套可复用的流水线：选题调研 → 脚本 → 配音 → 画面 → 配乐 → 封面 → 文案 → 归档

## 首次准备

把本仓库复制成你的工作目录（下称 `ROOT`，目录名随意，保持内部结构不变），然后：

1. **账号信息**：编辑 `00_账号与偏好.md`（账号名、底部签名、关注条、口播骨架、合规口径）。
2. **本人音色**：把你的参考音频放到 `00_声纹档案/ref.wav`（10~30 秒、单人、清晰普通话），逐字稿存 `00_声纹档案/ref.txt`；也可以写进 `00_声纹档案/voice_profile.json` 的 `ref_audio` / `ref_text`（相对 `00_声纹档案/`）。
3. **本人照片**：把一张清晰正脸照放到 `06_封面/素材/portrait_ref.jpg`（不随仓库分发，自己放；不要用明星 / 博主照片）。风格参考底图已带 `06_封面/素材/封面底图_霓虹紫.jpg`。
4. **环境**（见 `README.md`）：Python 3.10+（`qwen-tts`、`torch` CPU、`numpy`、`soundfile`、`Pillow`）、`ffmpeg/ffprobe`、Node 18+ 且能 `require('playwright')` 并装好 Chromium、可选 Agent Reach（`agent-reach setup`）。
5. **把示例复制成当日输入**：
   ```bash
   cp 02_脚本/script.example.json 02_脚本/script.json
   cp 04_画面/content.example.json 04_画面/content.json
   cp 06_封面/cover.example.json 06_封面/cover.json
   ```

环境变量（可选）：`MINO_PY`（跑 TTS 的 Python，含 qwen-tts）、`QWEN_TTS_MODEL_PATH`（本地模型目录或模型 id）、`PLAYWRIGHT_PATH`（playwright 模块路径）、`COVER_FONT`（中文粗体字体路径）。

## 每日流程（详细规范见 `08_每日流水线/每日任务说明.md`）

### 1) 选题调研

```bash
python 08_每日流水线/fetch_trends.py
```

- 先用 **Agent Reach**（本地只读 CLI）抓 B 站视频搜索（4 个 AI 技能类查询词，按播放量排序，含播放 / 时长 / 链接）与 YouTube 搜索；
- 再用 GitHub Search API 找新仓库 / 近期高热 Agent 仓库，并抓 Hacker News；
- 输出 `每日调研/<日期>_候选.md`。小红书是可选渠道（默认未开启；`agent-reach add xiaohongshu` + 本人 `agent-reach login xiaohongshu` 后加 `--xhs`）；
- 用 `agent-reach bilibili read <链接>`、`agent-reach github read owner/repo` 或打开仓库页复核；
- 选 1 个：有 GitHub 仓库 + 对自媒体/内容创作有直接场景 + 近一周有真实热度；Stars / License 以仓库页为准，写进内容标 `[需核验]`。

### 2) 写三份 JSON

- `02_脚本/script.json`：5 句骨架 `L1 hook → L2 research → L3 teardown → L4 install → L5 cta`；每句 `tts`（单句 ≤ 约 55 字）+ `beats`（每屏字幕 `|` 换行，每行 ≤ 11 全角字，`hl` 是 `text` 里的原样子串）。A 场景 ≥ 5 条 beats、B/C/D ≥ 4 条、L5 ≥ 2 条（动画按下标驱动）。
- `04_画面/content.json`：5 个场景的全部画面文案与数字（字段与字数上限见任务说明第 2.2 节，超长会顶出卡片）。
- `06_封面/cover.json`：`small`（≤5 全角）、`big`（≤5 全角字宽）、`pill`（≤26 字符）、`base`（当日底图相对 `06_封面/` 的路径）。

**封面人物必须用本人照片生成**：先用 ImageGen 生成当日无文字底图，再叠字。

- 参考图顺序固定：图 1 = `06_封面/素材/portrait_ref.jpg`（本人照片，人物原型）；图 2 = `06_封面/素材/封面底图_霓虹紫.jpg`（风格与构图参考，或上一版本人底图）；
- 提示词模板与道具替换见 `06_封面/封面底图提示词.md`；生成 3:4 底图存 `06_封面/素材/封面底图_<日期>.png`，把 `"base": "素材/封面底图_<日期>.png"` 写进 `cover.json`；
- 单张参考图 > 5MB 先压小图；生图后先看一遍：神似本人（五官、发色/发型）、画面无文字 / logo、人物在右侧不挡底部 40% 大字区；不合格重生成一次。

### 3) 预览 → 一键产出

```bash
# 先快速看 5 个场景版式（只出预览图，几秒）
node 08_每日流水线/render_video.mjs --times 5,16,28,38,47
# 再跑全流程（配音 5 句 CPU 约 8~10 分钟 + 渲染 1080×1920 约 4 分钟）
python 08_每日流水线/build_all.py --date YYYY-MM-DD
```

`build_all.py` 依次：写 `04_画面/content.js` → 克隆配音 → 裁静音 / 拼口播 / 生成 `timeline.js` 与 `字幕.srt` → 合成 124 BPM 配乐 → 逐帧截图 + ffmpeg 编码带配乐成片 → 纯人声版 → 封面（按 `cover.json` 的 `base` 传 `--base`）→ 归档到 `每日产出/<日期>/`。
`--skip-tts` 复用已生成的 `03_配音/lines/*.wav`（只改了画面 / 封面时用）。

### 4) 验收（4 条全过才算完）

1. 5 张 `_preview_*.jpg`：字幕不超框、卡片文字不截断、英文/数字不顶边；
2. 成片 `ffprobe`：45~55s、1080×1920、30fps、h264 + aac；
3. 抽首 / 中 / 尾帧：账号名、关注条在画面内且未被裁；
4. 封面：标题字都在画布内、不压脸；人物神似本人照片。

### 5) 发布文案

按 `07_发布文案/发布文案.example.md` 的固定结构写 `07_发布文案/发布文案.md`：视频号（短标题 3 版 ≤16 字 + 描述 + 话题 + 置顶评论）、小红书（标题 3 版 ≤20 字 + 正文 + 标签）、抖音（≤55 字文案 + 话题），末尾附发布前自检表。

## 红线

- 只用本人的声音与照片，不用别人的音色 / 明星 / 博主照片；
- 不伪造平台数据（播放量、点赞、Stars、热榜名次），仓库数字以仓库页为准；画面里的「示意图 / 示例」字样不要删；
- 文案不用绝对化用语（最 / 第一 / 唯一 / 100%），导流只在站内评论区引导；
- 不编造用户或平台提供方的数据；缺失就标 `[需核验]` 或 `[需本人提供]`。
