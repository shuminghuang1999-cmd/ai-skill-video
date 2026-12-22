# -*- coding: utf-8 -*-
"""每日选题调研：Agent Reach 抓多平台 AI 技能内容 + GitHub / Hacker News 补开源仓库与社区热帖。

数据源：
  1) Agent Reach（本地只读 CLI，已 `agent-reach setup`）：
     - B 站视频搜索（含播放量 / 时长 / 链接）
     - YouTube 视频搜索
     - 小红书搜索（可选，需 `agent-reach add xiaohongshu` + 登录后加 --xhs）
  2) GitHub Search API（新仓库 / 近期高热 Agent 仓库）
  3) Hacker News Algolia（近 48 小时 AI / Agent 高热故事）

输出：每日调研/<YYYY-MM-DD>_候选.md（或 --out 指定路径）
用法：python fetch_trends.py [--days 7] [--new-days 21] [--xhs] [--no-agent-reach]
                            [--ar-timeout 90] [--out path]
"""
import argparse, datetime, json, os, shutil, subprocess, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "每日调研"
UA = "Mino-AI-Daily/1.0 (research script)"

# Agent Reach 各平台查询词（改这里就能换方向）
BILI_QUERIES = ["AI 技能", "AI Agent 技能", "WorkBuddy 技能", "Claude Skills"]
YT_QUERIES = ["AI agent skills tutorial", "Claude skills workflow"]
XHS_QUERY = "AI 技能"


# ---------------------------------------------------------------- Agent Reach
def find_agent_reach():
    """定位 agent-reach 可执行文件（uv tool 默认装在 ~/.local/bin，可能不在 PATH）。"""
    p = shutil.which("agent-reach")
    if p:
        return p
    names = ("agent-reach.exe", "agent-reach.cmd", "agent-reach") if os.name == "nt" else ("agent-reach",)
    for base in (Path.home() / ".local" / "bin", Path.home() / ".cargo" / "bin"):
        for n in names:
            c = base / n
            if c.exists():
                return str(c)
    return None


AGENT_REACH = find_agent_reach()


def ar_call(channel, action, *args, limit=8, timeout=90):
    """调用 agent-reach <channel> <action> ... --limit N，返回 (items, err_str)。
    CLI 输出单个 JSON 对象：ok / items / error{code,message,hint}。"""
    if not AGENT_REACH:
        return None, "未找到 agent-reach（先运行 agent-reach setup；默认在 ~/.local/bin）"
    cmd = [AGENT_REACH, channel, action, *[str(x) for x in args], "--limit", str(limit)]
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="ignore", timeout=timeout)
    except subprocess.TimeoutExpired:
        return None, f"超时（>{timeout}s；可能需要登录或通道暂不可用）"
    except Exception as e:
        return None, f"启动失败：{e}"
    out = (p.stdout or "").strip()
    try:
        d = json.loads(out[out.index("{"):])
    except Exception:
        msg = (p.stderr or out or f"exit {p.returncode}").strip().splitlines()
        return None, (msg[-1] if msg else f"exit {p.returncode}")[:160]
    if d.get("ok"):
        return d.get("items") or [], None
    e = d.get("error") or {}
    parts = [str(e.get("code") or "ERROR")]
    if e.get("message"):
        parts.append(str(e["message"])[:80])
    if e.get("hint"):
        parts.append("→ " + str(e["hint"])[:90])
    return None, " ".join(parts)


def fmt_num(n):
    try:
        n = int(n)
    except Exception:
        return "-"
    if n >= 10000:
        return f"{n / 10000:.1f} 万"
    return str(n)


def fmt_dur(v):
    if v is None or v == "":
        return "-"
    if isinstance(v, (int, float)):
        s = int(v)
        return f"{s // 60}:{s % 60:02d}"
    return str(v)


def esc(s):
    return str(s or "").replace("|", "/").replace("\n", " ").strip()


def collect_ar(out, title, channel, action, queries, limit, timeout, kind):
    """跑一组 Agent Reach 查询，写一个 Markdown 小节。kind: bilibili | youtube | xhs"""
    out += [f"## {title}", ""]
    if not AGENT_REACH:
        out += ["（本机未找到 agent-reach，跳过；安装见 https://github.com/Panniantong/Agent-Reach ）", ""]
        return
    seen, rows, errs = set(), [], []
    for q in queries:
        items, err = ar_call(channel, action, q, limit=limit, timeout=timeout)
        if err:
            errs.append(f"- `{q}`：{err}")
            continue
        for it in items or []:
            raw = it.get("raw") or {}
            key = it.get("url") or raw.get("bvid") or (str(it.get("title")), str(it.get("author")))
            if key in seen:
                continue
            seen.add(key)
            rows.append({
                "title": esc(it.get("title")),
                "author": esc(it.get("author")),
                "url": it.get("url") or "",
                "play": raw.get("play") or raw.get("view") or raw.get("view_count") or raw.get("viewCount"),
                "dur": raw.get("duration"),
                "date": (it.get("published_at") or "")[:10],
            })
        time.sleep(1.2)
    rows.sort(key=lambda r: -(int(r["play"]) if str(r["play"]).isdigit() else 0))
    rows = rows[:18]
    if rows:
        if kind == "bilibili":
            out += ["| 标题 | UP主 | 播放 | 时长 | 链接 |", "|---|---|---:|---|---|"]
            for r in rows:
                out.append(f"| {r['title']} | {r['author']} | {fmt_num(r['play'])} | {fmt_dur(r['dur'])} | {r['url'] or '（无链接）'} |")
            out += ["", "> B 站搜索结果按相关性返回，播放量为结果页数字，不是实时热榜；按播放量从高到低排，`[需平台核验]`。", ""]
        elif kind == "youtube":
            out += ["| 标题 | 频道 | 时长 | 链接 |", "|---|---|---|---|"]
            for r in rows:
                out.append(f"| {r['title']} | {r['author']} | {fmt_dur(r['dur'])} | {r['url'] or '（无链接）'} |")
            out += [""]
        else:
            out += ["| 标题 | 作者 | 链接 |", "|---|---|---|"]
            for r in rows:
                out.append(f"| {r['title']} | {r['author']} | {r['url'] or '（无链接）'} |")
            out += [""]
    else:
        out += ["（无结果）", ""]
    for e in errs[:4]:
        out.append(f"> 抓取提示：{e}")
    if errs:
        out.append("")


# ---------------------------------------------------------------- GitHub / HN
def get_json(url, timeout=25, retry_wait=65):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8", "ignore"))
    except urllib.error.HTTPError as e:
        if e.code in (403, 429) and retry_wait:
            print(f"  [rate-limit] 等待 {retry_wait}s 后重试一次 …", flush=True)
            time.sleep(retry_wait)
            req2 = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
            with urllib.request.urlopen(req2, timeout=timeout) as r:
                return json.loads(r.read().decode("utf-8", "ignore"))
        raise


def gh_search(q, sort="stars", per_page=10):
    url = "https://api.github.com/search/repositories?" + urllib.parse.urlencode(
        {"q": q, "sort": sort, "order": "desc", "per_page": per_page})
    return get_json(url).get("items", [])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=7)
    ap.add_argument("--new-days", type=int, default=21, help="新仓库查询的时间窗（默认 21 天）")
    ap.add_argument("--xhs", action="store_true", help="同时查小红书（需先 agent-reach add xiaohongshu 并登录）")
    ap.add_argument("--no-agent-reach", action="store_true", help="跳过 Agent Reach，只跑 GitHub / HN")
    ap.add_argument("--ar-timeout", type=int, default=90, help="单次 Agent Reach 调用超时秒数")
    ap.add_argument("--out", type=Path, default=None)
    a = ap.parse_args()
    today = datetime.date.today()
    since = (today - datetime.timedelta(days=a.days)).isoformat()
    since_new = (today - datetime.timedelta(days=a.new_days)).isoformat()
    since_ts = int(datetime.datetime.combine(today - datetime.timedelta(days=2), datetime.time()).timestamp())

    out = [f"# 每日选题候选 · {today.isoformat()}", "",
           f"> 时间窗：近 {a.days} 天（since {since}）；数据源：Agent Reach（B站 / YouTube{' / 小红书' if a.xhs else ''} 搜索）＋ GitHub Search API ＋ Hacker News Algolia。数字为抓取时刻接口返回，`[需平台核验]`。", ""]

    # ---------- 1) Agent Reach：多平台视频 / 笔记 ----------
    if not a.no_agent_reach:
        collect_ar(out, "Agent Reach · B 站视频（AI 技能方向）", "bilibili", "search", BILI_QUERIES, 8, a.ar_timeout, "bilibili")
        collect_ar(out, "Agent Reach · YouTube（AI Agent Skills）", "youtube", "search", YT_QUERIES, 8, a.ar_timeout, "youtube")
        if a.xhs:
            collect_ar(out, "Agent Reach · 小红书（AI 技能）", "xiaohongshu", "search", [XHS_QUERY], 8, a.ar_timeout, "xhs")
        else:
            out += ["## Agent Reach · 小红书（未开启）", "",
                    "默认不查小红书（开源通道为可选渠道，需要登录）。要加入：终端执行 `agent-reach add xiaohongshu`，再 `agent-reach login xiaohongshu` 由本人登录，之后运行本脚本加 `--xhs`。", ""]
        out += ["## 候选视频怎么看", "",
                "- 优先点开播放量高、标题带「新 / 实测 / 免费 / 开源 / 教程」的 B 站视频，用 `agent-reach bilibili read <链接>` 看简介与 UP 主；",
                "- 视频里提到的技能/工具有 GitHub 仓库的，转到下面 GitHub 区核对 Stars、License、最近推送时间；",
                "- 视频标题与播放量只是选题线索，不写进成片文案，除非明确标 `[需平台核验]`。", ""]

    # ---------- 2) GitHub 候选 ----------
    cols = "| 仓库 | Stars | 语言 | 最近推送 | 简介 | 链接 |\n|---|---:|---|---|---|---|"
    queries = [
        ("GitHub · 新仓库 · Agent Skills 类", f'(skills OR skill) in:name,description created:>{since_new}'),
        ("GitHub · 新仓库 · AI Agent 工具", f'(agent OR agents) in:name,description created:>{since_new} stars:>300'),
        ("GitHub · 近期高热 · 通用 Agent", f'agent pushed:>{since} stars:>500'),
        ("GitHub · 近期高热 · AI Agent", f'"ai agent" pushed:>{since} stars:>1000'),
    ]
    seen = set()
    for title, q in queries:
        out += [f"## {title}", "", cols]
        try:
            items = gh_search(q)
        except Exception as e:
            hint = "（GitHub 未登录搜索接口限流 10 次/分钟：等 60 秒重跑；403/422 时减少查询次数）" if "403" in str(e) or "422" in str(e) else ""
            out += [f"（抓取失败：{e}）{hint}", ""]
            continue
        finally:
            time.sleep(2.5)
        n = 0
        for it in items:
            full = it.get("full_name")
            if full in seen:
                continue
            seen.add(full)
            desc = (it.get("description") or "").replace("|", "/").replace("\n", " ")[:90]
            out.append(f"| {full} | {it.get('stargazers_count', 0)} | {it.get('language') or '-'} | {(it.get('pushed_at') or '')[:10]} | {desc} | {it.get('html_url')} |")
            n += 1
        if n == 0:
            out.append("| （无结果） | | | | | |")
        out += [""]

    # ---------- 3) Hacker News ----------
    out += ["## Hacker News · 近 48 小时高热（AI / Agent 相关）", ""]
    try:
        hn = get_json("https://hn.algolia.com/api/v1/search_by_date?" + urllib.parse.urlencode(
            {"query": "AI agent", "tags": "story", "numericFilters": f"points>40,created_at_i>{since_ts}", "hitsPerPage": 12}))
        hits = hn.get("hits", [])
        if hits:
            for h in hits:
                out.append(f"- [{h.get('points', 0)} 分] {h.get('title')} — {(h.get('objectID') and 'https://news.ycombinator.com/item?id=' + h['objectID']) or ''}")
        else:
            out.append("- （近期无达标故事）")
    except Exception as e:
        out.append(f"- （抓取失败：{e}）")

    out += ["", "## 选题建议怎么写", "",
            "- 从上表挑 1 个 **有 GitHub 仓库、近一周有明显热度、对自媒体/内容创作有直接场景** 的技能；",
            "- 到仓库页核实 Stars / License / 语言 / 一句话简介，再写入 `02_脚本/script.json` 与 `04_画面/content.json`；",
            "- 找不到合适候选时，换更宽的查询词再跑一次，或改做「上周爆款技能的进阶用法」。", ""]

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    dst = a.out or (OUT_DIR / f"{today.isoformat()}_候选.md")
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text("\n".join(out), encoding="utf-8")
    print("written", dst)


if __name__ == "__main__":
    main()
