# -*- coding: utf-8 -*-
"""用本地 Qwen3-TTS 克隆用户本人音色，批量合成口播。

用法：
  .qwen/venv/Scripts/python.exe tts_clone.py --input lines.json --out-dir out
  lines.json: [{"id":"s01","text":"..."}, ...]

参考音频/参考文本：默认依次取 00_声纹档案 下
  1) voice_profile.json 里的 ref_audio / ref_text 文件名（相对 00_声纹档案/）；
  2) ref.wav + ref.txt；
  3) 旧命名 2026-06-04_飞书接入Codex_本人原声_24k.wav + 参考文本_2026-06-04.txt。
也可用 --ref-audio / --ref-text 显式指定。文本必须是参考音频的逐字稿（10~30 秒清晰普通话）。
"""
import argparse, json, os, re, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]          # ai-skill-video/
ARCHIVE = ROOT / "00_声纹档案"
DEFAULT_REF = ARCHIVE / "2026-06-04_飞书接入Codex_本人原声_24k.wav"
DEFAULT_REF_TEXT = ARCHIVE / "参考文本_2026-06-04.txt"
# 模型路径：优先 --model-path / 环境变量 QWEN_TTS_MODEL_PATH；否则读 QWEN_TTS_MODEL_FILE 或 ~/.qwen-tts/model_path.txt；
# 都没有则回退模型 id（Qwen/Qwen3-TTS-12Hz-0.6B-Base，需本机已缓存或联网下载）
DEFAULT_MODEL_FILE = Path(os.environ.get("QWEN_TTS_MODEL_FILE") or (Path.home() / ".qwen-tts" / "model_path.txt"))
DEFAULT_MODEL_ID = "Qwen/Qwen3-TTS-12Hz-0.6B-Base"

SETTINGS = {"temperature": 0.55, "top_k": 40, "repetition_penalty": 1.1, "max_new_tokens": 420}


def resolve_model_path(cli_value: str) -> str:
    if cli_value:
        return cli_value.strip()
    env = os.environ.get("QWEN_TTS_MODEL_PATH", "").strip()
    if env:
        return env
    for f in (DEFAULT_MODEL_FILE,):
        try:
            if f.exists():
                v = f.read_text(encoding="utf-8").strip()
                if v:
                    return v
        except Exception:
            pass
    return DEFAULT_MODEL_ID


def resolve_refs():
    """返回 (参考音频, 参考文本) 默认路径：voice_profile.json → ref.wav/ref.txt → 旧命名。"""
    prof = ARCHIVE / "voice_profile.json"
    if prof.exists():
        try:
            p = json.loads(prof.read_text(encoding="utf-8"))
            ra, rt = p.get("ref_audio"), p.get("ref_text")
            if ra and rt and (ARCHIVE / ra).exists() and (ARCHIVE / rt).exists():
                return str(ARCHIVE / ra), str(ARCHIVE / rt)
        except Exception:
            pass
    if (ARCHIVE / "ref.wav").exists() and (ARCHIVE / "ref.txt").exists():
        return str(ARCHIVE / "ref.wav"), str(ARCHIVE / "ref.txt")
    return str(DEFAULT_REF), str(DEFAULT_REF_TEXT)


def clean_text(t: str) -> str:
    # 去掉会干扰韵律的括号提示与重复空白；数字/英文保持原样
    t = re.sub(r"[（(]\s*[^)）]{0,12}(停顿|重音|笑|咳|语气)[^)）]{0,12}[)）]", "", t)
    t = t.replace("……", "，").replace("...", "，")
    return re.sub(r"\s+", " ", t).strip()


def main():
    ref_a, ref_t = resolve_refs()
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True, type=Path)
    ap.add_argument("--out-dir", required=True, type=Path)
    ap.add_argument("--ref-audio", default=ref_a)
    ap.add_argument("--ref-text", default=ref_t)
    ap.add_argument("--batch-size", type=int, default=2)
    ap.add_argument("--threads", type=int, default=8)
    ap.add_argument("--seed", type=int, default=6100)
    ap.add_argument("--model-path", default="", help="Qwen3-TTS 本地模型目录或模型 id（默认读 QWEN_TTS_MODEL_PATH / ~/.qwen-tts/model_path.txt）")
    ap.add_argument("--only", default="", help="逗号分隔的 id，仅重做这些句子")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    items = json.loads(a.input.read_text(encoding="utf-8-sig"))
    if isinstance(items, dict):
        items = items.get("lines", [])
    items = [it if isinstance(it, dict) else {"id": f"s{i+1:02d}", "text": it} for i, it in enumerate(items)]
    for it in items:
        it["text"] = clean_text(it["text"])
        it.setdefault("id", f"s{items.index(it)+1:02d}")
    ref_text = Path(a.ref_text).read_text(encoding="utf-8").strip()
    if a.dry_run:
        print(json.dumps({"lines": len(items), "chars": sum(len(i["text"]) for i in items),
                          "ref": a.ref_audio, "ref_chars": len(ref_text)}, ensure_ascii=False))
        return

    os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
    import soundfile as sf
    import torch
    from qwen_tts import Qwen3TTSModel

    torch.set_num_threads(a.threads)
    torch.set_num_interop_threads(1)
    model_path = resolve_model_path(a.model_path)
    local_only = Path(model_path).exists()
    t0 = time.time()
    model = Qwen3TTSModel.from_pretrained(model_path, device_map="cpu", dtype=torch.float32,
                                          attn_implementation="sdpa", local_files_only=local_only)
    print(f"[tts] model ready in {time.time()-t0:.1f}s", flush=True)

    a.out_dir.mkdir(parents=True, exist_ok=True)
    only = set(x.strip() for x in a.only.split(",") if x.strip())
    todo = [it for it in items if (not only or it["id"] in only)]
    for start in range(0, len(todo), a.batch_size):
        group = todo[start:start + a.batch_size]
        torch.manual_seed(a.seed + start)
        t1 = time.time()
        with torch.inference_mode():
            wavs, sr = model.generate_voice_clone(
                text=[g["text"] for g in group],
                language=["Chinese"] * len(group),
                ref_audio=a.ref_audio,
                ref_text=ref_text,
                **SETTINGS,
            )
        for g, wav in zip(group, wavs):
            out = a.out_dir / f"{g['id']}.wav"
            sf.write(str(out), wav, sr)
            dur = len(wav) / sr
            print(f"[tts] {g['id']} {dur:.2f}s ({time.time()-t1:.0f}s) {g['text'][:24]}", flush=True)


if __name__ == "__main__":
    main()
