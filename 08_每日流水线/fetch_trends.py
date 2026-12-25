# -*- coding: utf-8 -*-
"""每日选题调研：GitHub / Hacker News 原有抓取 + Agent Reach 站外扩面 + 外网时事热点资讯新闻，三类并行、互不替代。

口径：内容不限于 AI 技能分享——AI 技能、工具、热点事件、爆款玩法、自媒体选题都可以做。
数据源（三类并行，互不替代）：
  1) 原有每日抓取（保留）：
     - GitHub Search API（新仓库 / 近期高热 Agent 仓库）
     - Hacker News Algolia（近 48 小时 AI / Agent 高热故事）
     - WebSearch 补搜（由每日任务按 SOP 执行）
  2) 新增扩面：Agent Reach 本机只读 CLI（~/.local/bin/agent-reach）：
     - B 站视频搜索（播放量 / 时长 / 链接）
     - YouTube 视频搜索
     - 小红书搜索（可选渠道，已 add + 登录后自动纳入；未开启时给出提示）
  3) 外网时事热点 · 资讯新闻（不只扒 GitHub skill）：
     - Google News RSS 搜索（AI 视频 / AI Agent / AI 创作 / 中文 AI，近 N 天）
     - 科技外媒头条 RSS（Techmeme / The Verge AI / TechCrunch AI / Ars Technica / Wired AI / BBC Technology / MIT Technology Review / NYT Technology）

输出：每日调研/<YYYY-MM-DD>_候选.md（或 --out 指定路径）
用法：python fetch_trends.py [--days 7] [--new-days 21] [--no-agent-reach] [--no-xhs] [--xhs] [--no-news]
                            [--ar-timeout 90] [--news-timeout 20] [--out path]
"""
import argparse, datetime, email.utils, json, os, re, shutil, subprocess, sys, time, urllib.error, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "每日调研"
UA = "Mino-AI-Daily/1.0 (research script)"

# Agent Reach 扩面查询词（技能 / 工具 / 热点都覆盖；改这里就能换方向）
BILI_QUERIES = ["AI 技能", "AI 工具", "AI 热点", "AI 教程", "AI 自媒体"]
YT_QUERIES = ["AI skills tutorial", "AI agent tools", "AI news this week", "AI explained"]
XHS_QUERIES = ["AI 工具", "AI 热点", "AI 技能"]

# 外网时事热点 · 资讯新闻：Google News RSS 搜索（(显示名, 查询词, hl, gl, ceid)）
NEWS_GNEWS = [
    ("AI 视频 / 影视制作", "AI video generator OR AI filmmaking", "en-US", "US", "US:en"),
    ("AI Agent", "AI agent", "en-US", "US", "US:en"),
    ("AI 与创作者 / 内容行业", "AI creators content economy", "en-US", "US", "US:en"),
    ("人工智能 / AI 视频（中文）", "人工智能 AI 视频", "zh-CN", "CN", "CN:zh-Hans"),
]
# 外网科技媒体头条 RSS（(显示名, 链接)）
NEWS_FEEDS = [
    ("Techmeme", "https://www.techmeme.com/feed.xml"),
    ("The Verge · AI", "https://www.theverge.com/rss/ai-artificial-intelligence/index.xml"),
    ("TechCrunch · AI", "https://techcrunch.com/category/artificial-intelligence/feed/"),
    ("Ars Technica", "https://feeds.arstechnica.com/arstechnica/technology-lab"),
    ("Wired · AI", "https://www.wired.com/feed/tag/ai/latest/rss"),
    ("BBC Technology", "https://feeds.bbci.co.uk/news/technology/rss.xml"),
    ("MIT Technology Review", "https://www.technologyreview.com/feed/"),
    ("NYT Technology", "https://rss.nytimes.com/services/xml/rss/nyt/Technology.xml"),
]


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


def channel_installed(name):
    """看 agent-reach doctor --text 是否显示该通道已安装（not_added 表示还没 add）。"""
    if not AGENT_REACH:
        return False
    try:
        p = subprocess.run([AGENT_REACH, "doctor", "--text"], capture_output=True, text=True,
                           encoding="utf-8", errors="ignore", timeout=25)
    except Exception:
        return False
    for line in (p.stdout or "").splitlines():
        if re.search(r"\b" + re.escape(name) + r"\b", line):
            return "not_added" not in line
    return False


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
    rows = rows[:20]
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


# ---------------------------------------------------------------- 外网时事热点 · 资讯新闻
def http_get(url, timeout=20):
    req = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0 (compatible; Mino-AI-Daily/1.0)",
        "Accept": "application/rss+xml, application/xml, text/xml, */*",
    })
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def parse_ts(s):
    """解析 RSS pubDate（RFC 822）或 Atom updated（ISO 8601），返回 unix 时间戳；失败返回 None。"""
    if not s:
        return None
    s = str(s).strip()
    try:
        dt = email.utils.parsedate_to_datetime(s)
    except Exception:
        try:
            dt = datetime.datetime.fromisoformat(s.replace("Z", "+00:00"))
        except Exception:
            return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=datetime.timezone.utc)
    return dt.timestamp()


def parse_feed(xml_bytes):
    """兼容 RSS 2.0 / Atom，返回 [{title, link, source, ts}]。"""
    root = ET.fromstring(xml_bytes)
    items = []
    for it in root.findall(".//item"):
        items.append({
            "title": it.findtext("title") or "",
            "link": it.findtext("link") or "",
            "source": it.findtext("source") or "",
            "ts": parse_ts(it.findtext("pubDate")),
        })
    ns = {"a": "http://www.w3.org/2005/Atom"}
    for en in root.findall(".//a:entry", ns):
        ln = en.find("a:link", ns)
        items.append({
            "title": en.findtext("a:title", namespaces=ns) or "",
            "link": (ln.get("href") if ln is not None else "") or "",
            "source": "",
            "ts": parse_ts(en.findtext("a:published", namespaces=ns) or en.findtext("a:updated", namespaces=ns)),
        })
    return items


def fmt_news_time(ts):
    if not ts:
        return "-"
    return datetime.datetime.fromtimestamp(ts).strftime("%m-%d %H:%M")


def collect_news(out, days=7, timeout=20, limit=10):
    """第三源：外网时事热点资讯新闻（Google News 搜索 + 科技外媒 RSS）。"""
    cutoff = time.time() - days * 86400
    out += ["# 三、外网时事热点 · 资讯新闻（不只扒 GitHub skill）", "",
            f"> 抓取时刻：{datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}；只看近 {days} 天。"
            "Google News RSS 搜索（AI 视频 / AI Agent / AI 创作 / 中文 AI）+ 科技外媒头条 RSS。"
            "标题为原媒体标题、链接为原文链接，事实与数字以原文为准 `[需核验]`。", ""]
    seen = set()

    out += [f"## Google News · 热点搜索（近 {days} 天）", ""]
    any_ok = False
    for label, q, hl, gl, ceid in NEWS_GNEWS:
        url = "https://news.google.com/rss/search?" + urllib.parse.urlencode(
            {"q": f"{q} when:{days}d", "hl": hl, "gl": gl, "ceid": ceid})
        out += [f"### {label}", "", "| 时间 | 标题 | 来源 | 链接 |", "|---|---|---|---|"]
        try:
            items = parse_feed(http_get(url, timeout))
        except Exception as e:
            out += [f"| （抓取失败：{str(e)[:60]}） | | | |", ""]
            continue
        n = 0
        for it in sorted(items, key=lambda x: -(x["ts"] or 0)):
            if it["ts"] and it["ts"] < cutoff:
                continue
            if not it["title"] or it["title"] in seen:
                continue
            seen.add(it["title"])
            src = it["source"] or (it["title"].rsplit(" - ", 1)[-1] if " - " in it["title"] else "")
            out.append(f"| {fmt_news_time(it['ts'])} | {esc(it['title'])} | {esc(src)} | {it['link']} |")
            n += 1
            if n >= limit:
                break
        if n == 0:
            out.append("| （近 %d 天无结果） | | | |" % days)
        else:
            any_ok = True
        out.append("")

    out += [f"## 科技外媒头条 RSS（近 {days} 天）", "", "| 时间 | 标题 | 来源 | 链接 |", "|---|---|---|---|"]
    for name, url in NEWS_FEEDS:
        try:
            items = parse_feed(http_get(url, timeout))
        except Exception as e:
            out.append(f"| {fmt_news_time(None)} | （{name} 抓取失败：{str(e)[:50]}） | {name} | |")
            continue
        n = 0
        for it in items:
            if it["ts"] and it["ts"] < cutoff:
                continue
            title = it["title"].strip()
            if not title or title in seen:
                continue
            seen.add(title)
            out.append(f"| {fmt_news_time(it['ts'])} | {esc(title)} | {name} | {it['link']} |")
            n += 1
            if n >= 8:
                break
        if n == 0:
            out.append(f"| - | （近 {days} 天无新条目） | {name} | |")
    out += ["", "## 外网热点怎么用", "",
            "- 先用这一节扫一遍外网时事热点（AI 视频 / Agent / 创作者 / 平台动态），再和 GitHub、B 站、YouTube 候选一起比；**不要只看 GitHub skill 仓库**；",
            "- 热点类选题：至少找到 1 篇公开报道 / 官方公告 / 原文页面，写进脚本 `ref`，事实与数字以原文为准，成片里引用的数字标 `[需核验]`；",
            "- 工具 / 技能类选题：回到 GitHub 区核对 Stars / License / 语言 / 最近推送；",
            "- 外媒标题只作线索，不直接照抄进文案；观点表达用 Mino 的口吻重写，合规要求见 `00_账号与偏好.md`。", ""]
    return any_ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=7)
    ap.add_argument("--new-days", type=int, default=21, help="新仓库查询的时间窗（默认 21 天）")
    ap.add_argument("--xhs", action="store_true", help="强制尝试小红书（默认：已安装并登录后自动纳入）")
    ap.add_argument("--no-xhs", action="store_true", help="本次不查小红书")
    ap.add_argument("--no-agent-reach", action="store_true", help="跳过 Agent Reach，只跑原有 GitHub / HN 抓取")
    ap.add_argument("--ar-timeout", type=int, default=90, help="单次 Agent Reach 调用超时秒数")
    ap.add_argument("--no-news", action="store_true", help="跳过外网时事热点资讯新闻（Google News + 外媒 RSS）")
    ap.add_argument("--news-timeout", type=int, default=20, help="单条新闻源抓取超时秒数")
    ap.add_argument("--out", type=Path, default=None)
    a = ap.parse_args()
    today = datetime.date.today()
    since = (today - datetime.timedelta(days=a.days)).isoformat()
    since_new = (today - datetime.timedelta(days=a.new_days)).isoformat()
    since_ts = int(datetime.datetime.combine(today - datetime.timedelta(days=2), datetime.time()).timestamp())

    xhs_installed = channel_installed("xiaohongshu") if not a.no_agent_reach else False
    try_xhs = (not a.no_xhs) and (a.xhs or xhs_installed)

    out = [f"# 每日选题候选 · {today.isoformat()}", "",
           f"> 时间窗：近 {a.days} 天（since {since}）；**三类来源并行、互不替代**：原有每日抓取（GitHub + Hacker News）、Agent Reach 扩面（B站 / YouTube / 小红书）、外网时事热点资讯新闻（Google News + 科技外媒 RSS）。",
           "> 选题范围：不限于 AI 技能分享——AI 技能 / 工具、热点事件、爆款玩法、自媒体选题都可以做。数字为抓取时刻接口返回，`[需平台核验]`。", ""]

    # ---------- 一、原有每日抓取（保留） ----------
    out += ["# 一、原有每日抓取（保留）", ""]

    gh_cols = "| 仓库 | Stars | 语言 | 最近推送 | 简介 | 链接 |\n|---|---:|---|---|---|---|"
    queries = [
        ("GitHub · 新仓库 · Agent Skills 类", f'(skills OR skill) in:name,description created:>{since_new}'),
        ("GitHub · 新仓库 · AI Agent 工具", f'(agent OR agents) in:name,description created:>{since_new} stars:>300'),
        ("GitHub · 近期高热 · 通用 Agent", f'agent pushed:>{since} stars:>500'),
        ("GitHub · 近期高热 · AI Agent", f'"ai agent" pushed:>{since} stars:>1000'),
    ]
    seen = set()
    for title, q in queries:
        out += [f"## {title}", "", gh_cols]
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

    out += ["## Hacker News · 近 48 小时高热（AI 相关）", ""]
    try:
        hn = get_json("https://hn.algolia.com/api/v1/search_by_date?" + urllib.parse.urlencode(
            {"query": "AI", "tags": "story", "numericFilters": f"points>40,created_at_i>{since_ts}", "hitsPerPage": 12}))
        hits = hn.get("hits", [])
        if hits:
            for h in hits:
                out.append(f"- [{h.get('points', 0)} 分] {h.get('title')} — {(h.get('objectID') and 'https://news.ycombinator.com/item?id=' + h['objectID']) or ''}")
        else:
            out.append("- （近期无达标故事）")
    except Exception as e:
        out.append(f"- （抓取失败：{e}）")
    out += [""]

    # ---------- 二、Agent Reach 扩面 ----------
    out += ["# 二、新增扩面 · Agent Reach（只增加候选，不替代上面的原有渠道）", ""]
    if not a.no_agent_reach:
        collect_ar(out, "Agent Reach · B 站视频（技能 / 工具 / 热点）", "bilibili", "search", BILI_QUERIES, 8, a.ar_timeout, "bilibili")
        collect_ar(out, "Agent Reach · YouTube（AI Skills / Tools / News）", "youtube", "search", YT_QUERIES, 8, a.ar_timeout, "youtube")
        if try_xhs:
            collect_ar(out, "Agent Reach · 小红书（AI 工具 / 热点 / 技能）", "xiaohongshu", "search", XHS_QUERIES, 8, a.ar_timeout, "xhs")
        else:
            out += ["## Agent Reach · 小红书（可选，未开启）", "",
                    "本次未查小红书：该通道为可选渠道，需先安装并登录。请在终端执行（由本人登录）：",
                    "",
                    "```",
                    "agent-reach add xiaohongshu",
                    "agent-reach login xiaohongshu",
                    "```",
                    "",
                    "完成后本脚本每天会自动纳入小红书；如已安装但暂时不想查，加 `--no-xhs`。", ""]
        out += ["## 候选视频怎么看", "",
                "- 优先点开播放量高、标题带「新 / 实测 / 免费 / 开源 / 教程 / 热点」的 B 站视频，用 `agent-reach bilibili read <链接>` 看简介与 UP 主；已登录时 `agent-reach bilibili subtitle <链接>` 可取字幕；",
                "- 视频里提到的技能/工具有 GitHub 仓库的，转到上面 GitHub 区核对 Stars、License、最近推送时间；",
                "- 视频标题与播放量只是选题线索，不写进成片文案，除非明确标 `[需平台核验]`。", ""]

    # ---------- 三、外网时事热点 · 资讯新闻 ----------
    if not a.no_news:
        collect_news(out, a.days, a.news_timeout)

    out += ["## 选题建议怎么写", "",
            "- 不限于技能分享：AI 技能 / 工具、热点事件、爆款玩法、行业变化、自媒体选题都可以做；**不要只扒 GitHub skill 仓库**，先看「三、外网时事热点」再定题；",
            "- 三条标准：① 有 GitHub 仓库，或有可核实的公开来源 / 原视频 / 页面；② 对自媒体、内容创作、AI 使用有直接场景；③ 近一周有真实热度；",
            "- 选技能 / 工具：到仓库页核实 Stars / License / 语言 / 最近推送 / 安装方式；",
            "- 选非技能热点：按标准五段逻辑改写（钩子 → 拆解 → 案例 → 落地 / 实操 → CTA），画面字段换口径：`hook.kicker`（如「全网热议 · 」）、`install.head`（如「WorkBuddy · 行动指令」）、`cta.head`，详见 `08_每日流水线/每日任务说明.md`；",
            "- 找不到合适候选时，换更宽的查询词再跑一次，或改做「上周热点的新角度 / 进阶用法」。", ""]

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    dst = a.out or (OUT_DIR / f"{today.isoformat()}_候选.md")
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text("\n".join(out), encoding="utf-8")
    print("written", dst)


if __name__ == "__main__":
    main()
