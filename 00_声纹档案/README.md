# 00_声纹档案 · 放你自己的声音样本

这个目录**不随仓库分发**（`.gitignore` 已忽略）。使用前放入：

| 文件 | 要求 |
|---|---|
| `ref.wav` | 10~30 秒、单人、背景安静、普通话清晰、语速自然的原始人声（24k 或 48k 采样、WAV，切勿混背景音乐 / 混响） |
| `ref.txt` | 与 `ref.wav` **逐字一致**的转写文本（含口头禅、语气词也保留；只去掉完全听不清的片段） |

也可以自定义文件名：在 `voice_profile.json` 写 `"ref_audio"` / `"ref_text"`（相对本目录），或直接给 `tts_clone.py` 传 `--ref-audio` / `--ref-text`。

## 建议的处理流程

1. 从你的录屏 / 录音里截取一段连续讲话（不要唱歌、不要多人对话、不要 BGM）；
2. 去掉首尾静音、整体响度归一到约 -16 LUFS（`ffmpeg -i in.wav -af "highpass=f=60,loudnorm=I=-16:TP=-1.5" -ar 24000 -ac 1 ref.wav`）；
3. 人工或 ASR 转写得到 `ref.txt`，核对逐字稿；文本越准，克隆越像；
4. 先 dry-run 看字数与参考是否读得到：

```bash
python 08_每日流水线/tts_clone.py --input 03_配音/tts_input.json --out-dir 03_配音/lines --dry-run
```

## voice_profile.json（可选）

记录本人授权、参考音频 sha256、模型与参数，便于留档。字段示例见 `voice_profile.example.json`。

## 边界

- 只克隆**本人**声音，需本人知情同意；不要用于冒充他人、伪造他人言论或绕过平台真人核验；
- 原始长录音 / 录屏建议留在本地备份，不必放进项目目录。
