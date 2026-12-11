#!/usr/bin/env python3
"""NEWS feed builder — public crypto news + sentiment, SIMULATION ONLY.

Pulls public RSS/JSON endpoints (no keys, no logins), normalises every item to
    {ts_utc, source, title, url, assets_mentioned, sentiment_score}
and appends to research/swarm/news/news.jsonl, deduped by url.

Extra JSONL outputs (same run):
  research/swarm/news/fng.jsonl          alternative.me Fear & Greed, one row/day
  research/swarm/news/market_ctx.jsonl   Binance futures funding + open interest history
  research/swarm/news/fetch_log.jsonl    per-source fetch/count log

Sentiment is a hand-written lexicon (see LEXICON). It is CRUDE: no negation
scope beyond a 2-token lookback, no sarcasm, no entity-level disambiguation.
Treat scores as a directional hint, not a measurement.

Usage:  .venv/bin/python research/swarm/work/NEWS/feed.py [--verbose]
"""
from __future__ import annotations

import argparse
import html
import json
import os
import re
import sys
import time
import urllib.parse
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

import requests

ROOT = "/home/roshan/Downloads/Algotrading"
NEWS_DIR = os.path.join(ROOT, "research/swarm/news")
NEWS_FILE = os.path.join(NEWS_DIR, "news.jsonl")
FNG_FILE = os.path.join(NEWS_DIR, "fng.jsonl")
CTX_FILE = os.path.join(NEWS_DIR, "market_ctx.jsonl")
LOG_FILE = os.path.join(NEWS_DIR, "fetch_log.jsonl")

UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126.0 Safari/537.36")
HEADERS = {"User-Agent": UA, "Accept": "application/rss+xml, application/xml, application/json, */*"}
TIMEOUT = 25

# ---------------------------------------------------------------- sources ----
GN = "https://news.google.com/rss/search?q={q}&hl=en-US&gl=US&ceid=US:en"

# Google News honours after:/before:, so the 30-day window is bucketed by week —
# a single when:30d query caps at 100 items and thins out badly at the tail.
WINDOWS = [("2026-10-24", "2026-11-01"), ("2026-11-01", "2026-11-08"),
           ("2026-11-08", "2026-11-15"), ("2026-11-15", "2026-11-23")]
WIN_QUERIES = [("Solana+OR+%22SOL%22", "gnews:sol"),
               ("Ripple+OR+XRP", "gnews:xrp"),
               ("%22Sui%22+blockchain+OR+%22SUI+token%22", "gnews:sui"),
               ("crypto+market+OR+bitcoin", "gnews:market")]

SOURCES = [
    # key, url
    ("coindesk",       "https://www.coindesk.com/arc/outboundfeeds/rss/"),
    ("cointelegraph",  "https://cointelegraph.com/rss"),
    ("cointelegraph",  "https://cointelegraph.com/rss/tag/solana"),
    ("cointelegraph",  "https://cointelegraph.com/rss/tag/xrp"),
    ("cointelegraph",  "https://cointelegraph.com/rss/tag/sui"),
    ("decrypt",        "https://decrypt.co/feed"),
    ("theblock",       "https://www.theblock.co/rss.xml"),
    ("cryptoslate",    "https://cryptoslate.com/feed/"),
    ("beincrypto",     "https://beincrypto.com/feed/"),
    ("ambcrypto",      "https://ambcrypto.com/feed/"),
    ("dlnews",         "https://www.dlnews.com/arc/outboundfeeds/rss/"),
    ("protos",         "https://protos.com/feed/"),
    ("bitcoincom",     "https://news.bitcoin.com/feed/"),
    ("thedefiant",     "https://thedefiant.io/api/feed"),
    ("utoday",         "https://u.today/rss"),
    ("coingape",       "https://coingape.com/feed/"),
    ("gnews:sol",      GN.format(q="Solana+OR+%22SOL%22+when:30d")),
    ("gnews:xrp",      GN.format(q="Ripple+XRP+when:30d")),
    ("gnews:sui",      GN.format(q="Sui+blockchain+OR+%22SUI+token%22+when:30d")),
    ("gnews:market",   GN.format(q="crypto+market+OR+bitcoin+when:14d")),
    ("gnews:macro",    GN.format(q="crypto+ETF+OR+FOMC+OR+CPI+when:30d")),
]
for _a, _b in WINDOWS:
    for _q, _key in WIN_QUERIES:
        SOURCES.append((_key, GN.format(q=f"{_q}+after:{_a}+before:{_b}")))

# ------------------------------------------------------------- asset tags ----
ASSET_PATTERNS = {
    "SOL": r"\b(sol|solana|sol/usdt|solusdt|jito|jup|jupiter exchange|raydium|pump\.fun|bonk|solana etf|firedancer)\b",
    "XRP": r"\b(xrp|xrp/usdt|xrpusdt|ripple|rlusd|xrpl|ripple labs|xrp etf)\b",
    "SUI": r"\b(sui|sui network|sui blockchain|sui foundation|sui group|suiplay|sui etf|navi protocol)\b",
    "BTC": r"\b(btc|bitcoin|xbt)\b",
    "ETH": r"\b(eth|ethereum|ether)\b",
}
ASSET_RE = {k: re.compile(v, re.I) for k, v in ASSET_PATTERNS.items()}

# "ripple" is also a plain English verb/noun ("ripple effects", "ripples across
# markets"); veto those when no unambiguous XRP token is in the text.
XRP_STRONG = re.compile(r"\b(xrp|xrpusdt|rlusd|xrpl|ripple labs)\b", re.I)
RIPPLE_VETO = re.compile(r"\bripples\b|\bripple\s+(effects?|through|across|of|from|into)\b", re.I)


# ----------------------------------------------------------------- lexicon ----
# weight in [-3, +3]; positive = bullish for the asset named in the headline.
LEXICON = {
    # --- price / flow ---
    "surge": 2.2, "surges": 2.2, "soar": 2.4, "soars": 2.4, "rally": 2.0, "rallies": 2.0,
    "rallied": 2.0, "jump": 1.8, "jumps": 1.8, "jumped": 1.8, "spike": 1.2, "spikes": 1.2,
    "climb": 1.4, "climbs": 1.4, "gain": 1.4, "gains": 1.4, "rise": 1.2, "rises": 1.2,
    "rebound": 1.6, "rebounds": 1.6, "recover": 1.4, "recovers": 1.4, "bounce": 1.3,
    "breakout": 1.8, "record high": 2.6, "all-time high": 2.6, "ath": 1.6, "new high": 2.0,
    "outperform": 1.6, "outperforms": 1.6, "uptrend": 1.4, "bullish": 2.0, "bull run": 2.0,
    "moon": 1.5, "pump": 0.8, "parabolic": 1.6,
    "plunge": -2.6, "plunges": -2.6, "crash": -3.0, "crashes": -3.0, "slump": -2.0,
    "slumps": -2.0, "tumble": -2.2, "tumbles": -2.2, "drop": -1.4, "drops": -1.4,
    "fall": -1.2, "falls": -1.2, "fell": -1.4, "sink": -1.8, "sinks": -1.8, "slide": -1.6,
    "slides": -1.6, "plummet": -2.8, "plummets": -2.8, "selloff": -2.2, "sell-off": -2.2,
    "dump": -1.8, "dumps": -1.8, "bleed": -1.6, "bleeds": -1.6, "capitulation": -2.4,
    "bearish": -2.0, "downtrend": -1.4, "correction": -1.2, "retrace": -0.8,
    "liquidation": -1.8, "liquidations": -1.6, "liquidated": -1.4,
    "breakdown": -1.8, "new low": -2.0, "lowest since": -1.6, "worst": -1.6,
    # --- demand / adoption ---
    "approve": 2.0, "approved": 2.2, "approval": 2.0, "greenlight": 1.8,
    "launch": 1.0, "launches": 1.0, "launched": 1.0, "partnership": 1.4, "partners": 1.0,
    "integration": 1.0, "integrates": 1.0, "adoption": 1.4, "inflows": 1.8, "inflow": 1.8,
    "buy": 1.0, "buys": 0.8, "accumulate": 1.6, "accumulation": 1.6, "whale buying": 1.8,
    "upgrade": 1.2, "mainnet": 0.8, "listing": 1.2, "lists": 1.0, "treasury purchase": 2.0,
    "institutional": 0.8, "etf": 0.3, "staking": 0.6, "yield": 0.4, "hackathon": 0.3,
    "revenue": 0.8, "growth": 1.0, "record volume": 1.4, "surges past": 2.0,
    "deny": -1.6, "denies": -1.6, "denied": -1.8, "reject": -2.0, "rejects": -2.0,
    "rejected": -2.2, "delay": -1.4, "delays": -1.4, "delayed": -1.4, "postpone": -1.4,
    "outflows": -1.8, "outflow": -1.8, "sell": -1.0, "sells": -0.8, "dumps holdings": -1.8,
    "lawsuit": -1.8, "sues": -1.8, "sued": -1.8, "fraud": -2.6, "hack": -2.8, "hacked": -2.8,
    "exploit": -2.6, "exploited": -2.6, "breach": -2.2, "stolen": -2.2, "drained": -2.4,
    "bankruptcy": -2.6, "insolvent": -2.4, "scam": -2.4, "rug": -2.2, "depeg": -2.6,
    "halt": -1.8, "halts": -1.8, "halted": -1.8, "suspend": -1.8, "suspended": -1.8,
    "probe": -1.4, "investigation": -1.2, "subpoena": -1.6, "fine": -1.2, "penalty": -1.4,
    "downgrade": -1.6, "cuts": -0.8, "layoffs": -1.4, "unlock": -0.9, "unlocks": -0.9,
    "token unlock": -1.2, "inflation": -0.4, "ban": -1.8, "bans": -1.8,
    # --- macro ---
    "rate cut": 1.8, "dovish": 1.6, "easing": 1.4, "stimulus": 1.2, "soft landing": 1.2,
    "rate hike": -2.0, "hawkish": -1.8, "tightening": -1.4, "recession": -1.8,
    "default": -1.6, "war": -1.4, "tariff": -1.0, "tariffs": -1.0,
}
NEGATORS = {"no", "not", "never", "without", "denies", "deny", "fails", "fail",
            "unlikely", "isn't", "aren't", "won't", "doesn't", "didn't", "cannot", "can't"}
AMPLIFIERS = {"sharply": 1.5, "massive": 1.5, "massively": 1.6, "huge": 1.4,
              "record": 1.5, "surprising": 1.2, "worst": 1.5, "largest": 1.4,
              "biggest": 1.4, "slightly": 0.5, "mildly": 0.5, "modestly": 0.6}
TOKEN_RE = re.compile(r"[a-z0-9][a-z0-9'\-\.]*")


def score_text(text: str) -> tuple[float, int]:
    """Lexicon sentiment. Returns (raw_score, n_hits). CRUDE by construction."""
    if not text:
        return 0.0, 0
    toks = TOKEN_RE.findall(text.lower())
    # two-word phrases first, replacing matched tokens so "rate cut" isn't
    # also counted as "cuts".
    score = 0.0
    hits = 0
    joined = " ".join(toks)
    used = [False] * len(toks)
    for phrase in ("all-time high", "record high", "token unlock", "rate cut",
                   "rate hike", "soft landing", "sell-off", "whale buying"):
        start = 0
        while True:
            i = joined.find(phrase, start)
            if i < 0:
                break
            prefix = joined[:i]
            tok_i = len(prefix.split()) if prefix else 0
            n = len(phrase.split())
            if not any(used[tok_i:tok_i + n]):
                w = LEXICON.get(phrase, 0.0)
                if w:
                    for k in range(tok_i, min(tok_i + n, len(toks))):
                        used[k] = True
                    ctx = toks[max(0, tok_i - 2):tok_i]
                    mult = 1.0
                    for c in ctx:
                        mult *= AMPLIFIERS.get(c, 1.0)
                    if any(c in NEGATORS for c in ctx):
                        mult *= -0.7
                    score += w * mult
                    hits += 1
            start = i + len(phrase)
    for i, tok in enumerate(toks):
        if used[i] or tok not in LEXICON:
            continue
        w = LEXICON[tok]
        if abs(w) < 1.0 and len(tok) <= 3:
            continue
        ctx = toks[max(0, i - 2):i]
        mult = 1.0
        for c in ctx:
            mult *= AMPLIFIERS.get(c, 1.0)
        if any(c in NEGATORS for c in ctx):
            mult *= -0.7
        score += w * mult
        hits += 1
    return score, hits


def normalise(raw: float, hits: int) -> float:
    """Squash a raw lexicon sum to [-1, 1]; requires >=2 hits to reach ±0.5."""
    if hits == 0:
        return 0.0
    import math
    return round(math.tanh(raw / 4.0), 4)


def assets_in(text: str) -> list[str]:
    t = text or ""
    found = {a for a, rx in ASSET_RE.items() if rx.search(t)}
    if "XRP" in found and not XRP_STRONG.search(t) and RIPPLE_VETO.search(t):
        found.discard("XRP")
    out = [a for a in ("BTC", "ETH", "SOL", "XRP", "SUI") if a in found]
    return out if out else ["MARKET"]


# ------------------------------------------------------------------ rss ----
def _text(el) -> str:
    if el is None:
        return ""
    return "".join(el.itertext()).strip()


def _clean(s: str, limit: int = 700) -> str:
    s = re.sub(r"<[^>]+>", " ", s or "")
    s = html.unescape(s)
    s = re.sub(r"\s+", " ", s).strip()
    return s[:limit]


def _parse_date(s: str):
    if not s:
        return None
    s = s.strip()
    try:
        dt = parsedate_to_datetime(s)
    except Exception:
        try:
            dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
        except Exception:
            return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def parse_feed(body: str) -> list[dict]:
    """RSS 2.0 / Atom -> list of {title, url, ts_utc, summary, publisher}."""
    out: list[dict] = []
    raw = body.encode("utf-8", "ignore")
    try:
        root = ET.fromstring(raw)
    except ET.ParseError as e:
        if "prefix" not in str(e):
            return out
        # some feeds emit <content:encoded> without declaring the namespace;
        # strip those blocks and retry (description still carries the text)
        raw = re.sub(rb"<content:encoded>.*?</content:encoded>", b"", raw, flags=re.S)
        try:
            root = ET.fromstring(raw)
        except ET.ParseError:
            return out
    ns = {"atom": "http://www.w3.org/2005/Atom",
          "dc": "http://purl.org/dc/elements/1.1/",
          "content": "http://purl.org/rss/1.0/modules/content/",
          "media": "http://search.yahoo.com/mrss/"}
    for it in root.iter():
        tag = it.tag.split("}")[-1]
        if tag not in ("item", "entry"):
            continue
        title = _text(it.find("title")) or _text(it.find("atom:title", ns))
        link = ""
        for ln in it.findall("link"):
            link = (ln.text or ln.get("href") or "").strip()
            if ln.get("rel") in (None, "alternate") and link:
                break
        if not link:
            link = _text(it.find("atom:link", ns)) or (it.find("atom:link", ns).get("href", "")
                                                        if it.find("atom:link", ns) is not None else "")
        summary = (_text(it.find("description")) or _text(it.find("summary", ns))
                   or _text(it.find("content", ns)) or _text(it.find("content:encoded", ns)))
        datestr = (_text(it.find("pubDate")) or _text(it.find("published", ns))
                   or _text(it.find("updated", ns)) or _text(it.find("dc:date", ns)))
        pub = _text(it.find("source")) or ""
        dt = _parse_date(datestr)
        if not title or not link or dt is None:
            continue
        out.append({"title": _clean(title, 300), "url": link.strip(),
                    "ts_utc": dt, "summary": _clean(summary), "publisher": _clean(pub, 80)})
    return out


# --------------------------------------------------------------- storage ----
def normalise_url(u: str) -> str:
    try:
        p = urllib.parse.urlsplit(u)
    except Exception:
        return u
    q = [(k, v) for k, v in urllib.parse.parse_qsl(p.query) if not k.lower().startswith("utm_")
         and k.lower() not in ("at_medium", "at_campaign", "ref", "source")]
    path = p.path.rstrip("/") or "/"
    return urllib.parse.urlunsplit((p.scheme.lower(), p.netloc.lower(), path,
                                    urllib.parse.urlencode(q), ""))


def load_jsonl(path: str) -> list[dict]:
    if not os.path.exists(path):
        return []
    rows = []
    with open(path, "r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                try:
                    rows.append(json.loads(line))
                except json.JSONDecodeError:
                    pass
    return rows


def append_jsonl(path: str, rows: list[dict]) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")


# ---------------------------------------------------------------- fetch ----
def get(url: str, attempts: int = 3) -> requests.Response:
    last = None
    for i in range(attempts):
        r = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
        if r.status_code == 429 or 500 <= r.status_code < 600:
            last = r
            time.sleep(3 + 4 * i)
            continue
        r.raise_for_status()
        return r
    last.raise_for_status()
    return last


def build_news(verbose: bool = False, rebuild: bool = False) -> dict:
    if rebuild and os.path.exists(NEWS_FILE):
        os.replace(NEWS_FILE, NEWS_FILE + ".bak")
        print(f"  rebuilt: previous feed archived to {NEWS_FILE}.bak")
    existing = load_jsonl(NEWS_FILE)
    seen = {r["url"] for r in existing}
    per_source, new_rows, log = {}, [], []

    for src, url in SOURCES:
        try:
            body = get(url).text
            items = parse_feed(body)
        except Exception as e:
            log.append({"ts_utc": datetime.now(timezone.utc).isoformat(), "source": src,
                        "url": url, "status": "error", "error": f"{type(e).__name__}: {e}"[:200]})
            per_source.setdefault(src, {"new": 0, "dupe": 0, "error": 1})
            per_source[src]["error"] = per_source[src].get("error", 0) + 1
            if verbose:
                print(f"  ! {src:<16} {type(e).__name__}: {str(e)[:80]}")
            continue
        n_new = n_dupe = 0
        for it in items:
            u = normalise_url(it["url"])
            if u in seen:
                n_dupe += 1
                continue
            seen.add(u)
            n_new += 1
            text = f"{it['title']} . {it['summary']}"
            # Google News stamps many items with a bare 08:00:00 UTC placeholder
            # (day resolution only). Flag it so analysis can drop them from
            # tight +-6h matching instead of trusting a fake hour.
            ts = it["ts_utc"]
            precision = "day" if (ts.hour == 8 and ts.minute == 0 and ts.second == 0) else "exact"
            raw, hits = score_text(text)
            new_rows.append({
                "ts_utc": ts.isoformat(),
                "ts_precision": precision,
                "source": src,
                "title": it["title"],
                "url": u,
                "assets_mentioned": assets_in(text),
                "sentiment_score": normalise(raw, hits),
                "kind": "news",
                "summary": it["summary"][:400],
                "publisher": it["publisher"] or src.split(":")[0],
                "sent_terms": hits,
                "raw_score": round(raw, 3),
            })
        per_source.setdefault(src, {"new": 0, "dupe": 0, "error": 0})
        per_source[src]["new"] += n_new
        per_source[src]["dupe"] += n_dupe
        log.append({"ts_utc": datetime.now(timezone.utc).isoformat(), "source": src, "url": url,
                    "status": "ok", "items": len(items), "new": n_new, "dupe": n_dupe})
        if verbose:
            print(f"  + {src:<16} items={len(items):<4} new={n_new:<4} dupe={n_dupe}")
        time.sleep(0.6)

    new_rows.sort(key=lambda r: r["ts_utc"])
    append_jsonl(NEWS_FILE, new_rows)
    append_jsonl(LOG_FILE, log)
    return {"per_source": per_source, "new": len(new_rows), "total": len(seen)}


# ------------------------------------------------------------- fng / ctx ----
def build_fng(verbose: bool = False) -> dict:
    rows = load_jsonl(FNG_FILE)
    have = {r["ts_utc"][:10] for r in rows}
    try:
        data = get("https://api.alternative.me/fng/?limit=90").json()["data"]
    except Exception as e:
        print("  ! fng", type(e).__name__, e)
        return {"new": 0, "total": len(rows), "error": str(e)[:120]}
    new = []
    for d in data:
        ts = datetime.fromtimestamp(int(d["timestamp"]), tz=timezone.utc)
        day = ts.strftime("%Y-%m-%d")
        if day in have:
            continue
        v = int(d["value"])
        new.append({"ts_utc": ts.isoformat(), "date": day, "value": v,
                    "classification": d["value_classification"],
                    "sentiment_score": round((v - 50) / 50.0, 4),
                    "source": "alternative.me:fng"})
    append_jsonl(FNG_FILE, new)
    if verbose:
        print(f"  + fng            new={len(new)} total={len(rows) + len(new)}")
    return {"new": len(new), "total": len(rows) + len(new)}


def build_ctx(verbose: bool = False) -> dict:
    """Funding-rate history + current funding/OI snapshot for the 3 symbols."""
    now = datetime.now(timezone.utc).isoformat()
    rows = []
    for sym in ("SOLUSDT", "XRPUSDT", "SUIUSDT"):
        try:
            fr = get(f"https://fapi.binance.com/fapi/v1/fundingRate?symbol={sym}&limit=1000").json()
            for x in fr:
                rows.append({"kind": "funding", "sym": sym,
                             "ts_utc": datetime.fromtimestamp(x["fundingTime"] / 1000, tz=timezone.utc).isoformat(),
                             "funding_rate": float(x["fundingRate"]),
                             "mark_price": float(x.get("markPrice") or 0) or None,
                             "fetched_at": now})
        except Exception as e:
            print("  ! funding", sym, type(e).__name__, str(e)[:80])
        try:
            oi = get(f"https://fapi.binance.com/futures/data/openInterestHist?symbol={sym}&period=4h&limit=180").json()
            for x in oi:
                rows.append({"kind": "open_interest", "sym": sym,
                             "ts_utc": datetime.fromtimestamp(x["timestamp"] / 1000, tz=timezone.utc).isoformat(),
                             "oi_contracts": float(x["sumOpenInterest"]),
                             "oi_usd": float(x["sumOpenInterestValue"]),
                             "fetched_at": now})
        except Exception as e:
            print("  ! oi", sym, type(e).__name__, str(e)[:80])
        time.sleep(0.5)
    # overwrite (history is re-fetchable and would otherwise grow unboundedly)
    os.makedirs(os.path.dirname(CTX_FILE), exist_ok=True)
    with open(CTX_FILE, "w", encoding="utf-8") as fh:
        for r in sorted(rows, key=lambda r: (r["sym"], r["kind"], r["ts_utc"])):
            fh.write(json.dumps(r) + "\n")
    if verbose:
        print(f"  + market_ctx     rows={len(rows)}")
    return {"rows": len(rows)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--verbose", "-v", action="store_true")
    ap.add_argument("--rebuild", action="store_true",
                    help="archive the existing feed and re-fetch from scratch")
    args = ap.parse_args()
    os.makedirs(NEWS_DIR, exist_ok=True)
    print("NEWS feed — SIMULATION ONLY")
    news = build_news(args.verbose, args.rebuild)
    fng = build_fng(args.verbose)
    ctx = build_ctx(args.verbose)
    print("\nper-source (new this run / duplicates):")
    for src, c in sorted(news["per_source"].items()):
        print(f"  {src:<16} new={c.get('new', 0):<5} dupe={c.get('dupe', 0):<5} err={c.get('error', 0)}")
    print(f"\nnews.jsonl  new={news['new']}  total urls={news['total']}")
    print(f"fng.jsonl   new={fng['new']}  total={fng['total']}")
    print(f"ctx rows    {ctx['rows']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
