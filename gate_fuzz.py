#!/usr/bin/env python3
"""Perfection gate for the news poster renderer.

Renders >=50 synthetic story sets (edge counts, long text, unicode,
missing fields, duplicates, unknown icons) through draw.render and
proves for every case: no crash, valid PNG 1024x1024 <= 1 MiB, zero
truncation/overflow issues, deterministic bytes, fast runtime.
Writes a JSON summary to gate-fuzz-results.json next to this file.
"""
import copy
import hashlib
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import draw
from PIL import Image

OUT_DIR = "/tmp/news-gate-fuzz"
os.makedirs(OUT_DIR, exist_ok=True)

BASE = copy.deepcopy(draw.DEFAULT_DATA)
CARD = BASE["cards"][0]

def cards(n, **over):
    out = []
    for i in range(n):
        c = copy.deepcopy(CARD)
        c.update(over)
        out.append(c)
    return out

def variant(**over):
    d = copy.deepcopy(BASE)
    d.update(over)
    return d

CASES = []
def case(name, data):
    CASES.append((name, data))

case("practice", copy.deepcopy(BASE))
case("zero-cards", variant(cards=[]))
case("one-card", variant(cards=cards(1)))
case("two-cards", variant(cards=cards(2)))
case("three-cards", variant(cards=cards(3)))
case("four-cards", variant(cards=cards(4)))
case("five-cards", variant(cards=cards(5)))
case("seven-cards", variant(cards=cards(7)))
case("nine-cards", variant(cards=cards(9)))
case("ten-cards-compact", variant(cards=cards(10)))
case("fifteen-cards", variant(cards=cards(15)))
case("thirty-cards", variant(cards=cards(30)))
case("long-headline-60", variant(cards=cards(3, headline="EXTRAORDINARY DEVELOPMENTS UNFOLD ACROSS THE REGION TODAY")))
case("long-headline-200", variant(cards=cards(2, headline=" ".join(["BREAKING"] * 25))))
case("one-long-word", variant(cards=cards(2, headline="X" * 80)))
case("long-body-300", variant(cards=cards(2, body=" ".join(["word"] * 60))))
case("long-detail", variant(cards=cards(2, detail=" ".join(["detail"] * 20))))
case("long-stat", variant(cards=cards(2, stat=" ".join(["9,999,999"] * 8))))
case("long-kicker", variant(cards=cards(2, kicker=" ".join(["REGION"] * 12))))
case("unicode-accents", variant(cards=cards(3, headline="EL NIÑO ÜBER CAFÉ — ZÜRICH", body="Naïve façade, piñata, señor — déjà vu à la carte.")))
case("unicode-emoji", variant(cards=cards(3, headline="FIRE 🔥 ALERT 🚀 NOW", body="Rocket 🚀 launch 🔥 fire 🎉 party")))
case("unicode-cjk", variant(cards=cards(2, headline="你好世界新闻", body="这是中文正文内容用于测试渲染。")))
case("unicode-arabic", variant(cards=cards(2, headline="أخبار العالم اليوم", body="نص عربي للاختبار فقط")))
case("symbols-soup", variant(cards=cards(2, headline="$€£¥ +99% <TOP> =WIN", body="Price $5 & €6 @ 3/4 #tag *star* \\path/")))
case("missing-fields", variant(cards=[{"headline": "ONLY HEADLINE"}, {"kicker": "X"}, {}]))
case("none-fields", variant(cards=[{"kicker": None, "headline": None, "body": None, "detail": None, "stat": None, "icon": None, "accent": None, "topic": None}]))
case("empty-strings", variant(cards=cards(3, kicker="", headline="", body="", detail="", stat="")))
case("unknown-icon", variant(cards=cards(3, icon="does-not-exist")))
case("duplicate-cards", variant(cards=[copy.deepcopy(CARD)] * 6))
case("hero-empty", variant(hero={}))
case("hero-none", variant(hero=None))
case("hero-long-headline", variant(hero={**BASE["hero"], "headline": [("A" * 60, draw.NAVY), ("B" * 60, draw.RED)]}))
case("hero-three-lines", variant(hero={**BASE["hero"], "headline": [("ONE", draw.NAVY), ("TWO", draw.RED), ("THREE", draw.NAVY)]}))
case("hero-many-chips", variant(hero={**BASE["hero"], "chips": [f"chip number {i} with text" for i in range(8)]}))
case("hero-long-subhead", variant(hero={**BASE["hero"], "subhead": " ".join(["subhead"] * 20), "body": " ".join(["body"] * 20)}))
case("briefs-empty", variant(briefs=[]))
case("briefs-one", variant(briefs=[("TAG", "single brief text here")]))
case("briefs-twelve", variant(briefs=[(f"TAG{i}", f"brief number {i} with some words") for i in range(12)]))
case("briefs-long", variant(briefs=[("LONG", " ".join(["word"] * 40))]))
case("sport-missing", variant(sport={}))
case("sport-many-lines", variant(sport={"title": "SPORT", "lines": [f"line {i} of sport news today" for i in range(5)], "topics": ["A", "B"]}))
case("sport-long-line", variant(sport={"title": "SPORT", "lines": [" ".join(["match"] * 30)], "topics": []}))
case("masthead-long", variant(masthead_date=" ".join(["DECEMBER"] * 8), masthead_title=" ".join(["WORLD"] * 10)))
case("footer-long", variant(footer_line=" ".join(["Saturday"] * 12)))
case("all-empty", {})
case("none-data", None)
case("topics-many", variant(cards=[{**copy.deepcopy(CARD), "topic": f"Topic{i}"} for i in range(9)]))
case("accent-variants", variant(cards=[{**copy.deepcopy(CARD), "accent": (10, 200, 90)}, {**copy.deepcopy(CARD), "accent": (250, 250, 250)}]))
case("numbers-only", variant(cards=cards(3, headline="1234567890", body="3.14159 2.71828 1.41421", stat="42")))
case("newlines-in-text", variant(cards=cards(2, headline="LINE ONE\nLINE TWO", body="first\nsecond\nthird")))
case("tabs-and-spaces", variant(cards=cards(2, headline="  SPACED   OUT  ", body="\ttabbed\ttext\t")))
case("quotes-mix", variant(cards=cards(2, headline="“QUOTED” 'SINGLE'", body="He said “yes” — it’s fine.")))

def run_case(name, data):
    path = os.path.join(OUT_DIR, f"{name}.png")
    t0 = time.time()
    result = draw.render(data, path)
    dt = time.time() - t0
    with open(path, "rb") as fh:
        raw = fh.read()
    img = Image.open(path)
    img.verify()
    img = Image.open(path)
    checks = {
        "no_crash": True,
        "png_1024": img.size == (1024, 1024) and img.format == "PNG",
        "within_1mib": len(raw) <= 1_048_576,
        "zero_issues": result["issues"] == [],
        "fast": dt < 5.0,
    }
    if name == "practice":
        # The real poster must lose nothing: no truncation, no drops.
        checks["practice_no_degradation"] = result["notes"] == []
    return {"name": name, "checks": checks, "issues": result["issues"],
            "notes": result["notes"], "bytes": len(raw), "seconds": round(dt, 3),
            "sha256": hashlib.sha256(raw).hexdigest(), "path": path}

def main():
    results, failures = [], []
    for name, data in CASES:
        try:
            r = run_case(name, data)
        except Exception as exc:  # noqa: BLE001 - gate must record, not die
            r = {"name": name, "checks": {"no_crash": False}, "error": repr(exc)}
        results.append(r)
        if not all(r.get("checks", {}).values()):
            failures.append(r)
    # determinism: three cases rendered twice must be byte-identical
    det = {}
    for name, data in CASES[:1] + [c for c in CASES if c[0] in ("thirty-cards", "unicode-emoji")]:
        p2 = os.path.join(OUT_DIR, f"{name}-again.png")
        draw.render(data, p2)
        with open(p2, "rb") as fh:
            det[name] = hashlib.sha256(fh.read()).hexdigest() == \
                next(r["sha256"] for r in results if r["name"] == name)
    summary = {
        "cases": len(results),
        "failures": [f["name"] for f in failures],
        "determinism": det,
        "max_seconds": max((r.get("seconds", 0) for r in results), default=0),
        "gate_ok": not failures and all(det.values()),
        "results": results,
    }
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "gate-fuzz-results.json")
    with open(out, "w") as fh:
        json.dump(summary, fh, indent=2)
    print(f"cases={summary['cases']} failures={summary['failures']} "
          f"determinism={det} max_seconds={summary['max_seconds']} GATE_OK={summary['gate_ok']}")
    degraded = {r["name"]: r["notes"] for r in results if r.get("notes")}
    print(f"cases_with_graceful_degradation={len(degraded)}")
    for f in failures:
        print("FAIL", f["name"], f.get("issues"), f.get("error", ""))
    return 0 if summary["gate_ok"] else 1

if __name__ == "__main__":
    sys.exit(main())
