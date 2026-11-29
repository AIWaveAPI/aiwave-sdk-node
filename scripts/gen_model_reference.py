#!/usr/bin/env python3
"""Generate MODEL_REFERENCE.md from the site's published full model catalog.

Usage:
    python3 scripts/gen_model_reference.py [--out MODEL_REFERENCE.md]

Reads the AIWave llms.txt catalog block (https://aiwave.live/llms.txt), which
the site builds from live data and which lists every on-sale model ID across
all account groups. The /api/pricing endpoint is account-group filtered — an
anonymous visitor sees only the default-group subset — so it is NOT used as
the catalog source; it is fetched only for a non-fatal scope note.

Verification: run scripts/verify_claims.py in aiwave-quickstart — that checker
reads the same published catalog. If claims pass, the reference is current.
"""
import argparse
import json
import re
import sys
import urllib.request
from datetime import date, datetime, timezone
from pathlib import Path

CATALOG_URL = "https://aiwave.live/llms.txt"
PRICING_URL = "https://aiwave.live/api/pricing"

CATALOG_BLOCK = re.compile(
    r"<!-- BEGIN AIWAVE MODEL CATALOG -->(.*?)<!-- END AIWAVE MODEL CATALOG -->",
    re.S,
)
# Catalog entries look like "- <model-id>: <link or note> (groups: a, b)".
# The (groups: ...) annotation is what distinguishes an entry from the
# block's navigation lines; IDs may themselves contain ":" (e.g. ":free").
CATALOG_ENTRY = re.compile(r"^-\s+(\S+):\s+.*\(groups:[^)]+\)")

FAMILY_PREFIXES = [
    ("DeepSeek", ["deepseek"]),
    ("GLM (Zhipu)", ["glm"]),
    ("Kimi (Moonshot)", ["kimi"]),
    ("Qwen (Alibaba)", ["qwen"]),
    ("Doubao (ByteDance)", ["doubao"]),
    ("StepFun", ["step"]),
    ("Xiaomi MiMo", ["xiaomi"]),
    ("MiniMax", ["minimax"]),
    ("Video — Kling (Kuaishou)", ["kling"]),
    ("Video — Wan (Alibaba)", ["wan3"]),
    ("Claude (coding-team)", ["claude"]),
    ("International", ["gpt", "gemini", "cohere", "nvidia", "happyhorse", "inclusionai"]),
]

# Refuse to regenerate from a truncated or reformatted catalog block.
MIN_CATALOG_SIZE = 50


def fetch_catalog_text():
    req = urllib.request.Request(CATALOG_URL, headers={"User-Agent": "aiwave-genref/2.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8")


def parse_catalog(text, min_size=MIN_CATALOG_SIZE):
    """Return the on-sale model IDs from the llms.txt catalog block."""
    m = CATALOG_BLOCK.search(text)
    if not m:
        raise ValueError("llms.txt has no AIWAVE MODEL CATALOG block")
    ids = []
    for line in m.group(1).splitlines():
        em = CATALOG_ENTRY.match(line.strip())
        if em:
            ids.append(em.group(1))
    if len(ids) != len(set(ids)):
        raise ValueError("catalog block contains duplicate model IDs")
    if len(ids) < min_size:
        raise ValueError(
            f"catalog block parsed only {len(ids)} entries — refusing to trust it"
        )
    return ids


def fetch_anonymous_ids():
    """Best-effort anonymous rate-card snapshot; never fatal."""
    try:
        req = urllib.request.Request(PRICING_URL, headers={"User-Agent": "aiwave-genref/2.0"})
        with urllib.request.urlopen(req, timeout=30) as r:
            data = json.loads(r.read().decode("utf-8"))
        models = data.get("models") or data.get("data") or []
        return {(m.get("model_name") or m.get("id") or "") for m in models}
    except Exception as exc:
        print(f"NOTE: anonymous rate card unavailable for the scope note: {exc}")
        return None


def family_of(model_name: str) -> str:
    n = model_name.lower()
    for label, prefixes in FAMILY_PREFIXES:
        for p in prefixes:
            if n.startswith(p):
                return label
    return "Other"


def render(model_ids) -> str:
    generated = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    lines = [
        "# AIWave Model Reference",
        "",
        "**Auto-generated from the site's published full catalog. Do not edit by hand.**",
        "",
        f"- Generated: {generated}",
        f"- Source: `{CATALOG_URL}` (full on-sale catalog, all account groups)",
        f"- Models on sale: **{len(model_ids)}**",
        "",
        "The public rate card at `/api/pricing` is account-group filtered; an",
        "anonymous visitor sees only the default-group subset of this list. This",
        "table lists every on-sale model ID across all groups.",
        "",
        "Regenerate with:",
        "",
        "```bash",
        "python3 scripts/gen_model_reference.py",
        "```",
        "",
        "Dated USD rates per model: https://aiwave.live/pricing",
        "Live availability: https://aiwave.live/models",
        "Request shape is not encoded in the catalog; check the model-specific docs before calling an API.",
        "",
        "---",
        "",
    ]

    groups: dict[str, list[str]] = {}
    for name in model_ids:
        groups.setdefault(family_of(name), []).append(name)

    for label, _ in FAMILY_PREFIXES + [("Other", [])]:
        items = groups.get(label)
        if not items:
            continue
        lines.append(f"## {label}")
        lines.append("")
        lines.append("| Model ID |")
        lines.append("|----------|")
        for name in sorted(items, key=str.lower):
            lines.append(f"| `{name}` |")
        lines.append("")

    lines += [
        "---",
        "",
        "This table lists model IDs only. Rates change as vendors update",
        "pricing — always confirm current numbers at https://aiwave.live/pricing.",
        "",
    ]
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="MODEL_REFERENCE.md")
    ap.add_argument("--check", action="store_true", help="compare the committed reference with the published catalog")
    args = ap.parse_args()

    ids = parse_catalog(fetch_catalog_text())
    out = render(ids)

    anon = fetch_anonymous_ids()
    if anon is not None:
        visible = len(anon & set(ids))
        extra = sorted(anon - set(ids))
        print(f"Scope: anonymous rate card lists {visible} of the {len(ids)} on-sale IDs (default-group subset).")
        if extra:
            print(f"NOTE: {len(extra)} rate-card ID(s) not yet in the published catalog: {', '.join(extra[:5])}")

    if args.check:
        try:
            current = Path(args.out).read_text(encoding="utf-8")
        except OSError as exc:
            print(f"ERROR: cannot read {args.out}: {exc}", file=sys.stderr)
            sys.exit(1)
        # Generated time is informational; the catalog content must match.
        stable = lambda text: re.sub(r"(?m)^- Generated: .*\n", "- Generated: <ignored>\n", text)
        if stable(current) != stable(out):
            print(f"ERROR: {args.out} differs from the published catalog; regenerate it.", file=sys.stderr)
            sys.exit(1)
        print(f"PASS: {args.out} matches the published catalog ({len(ids)} models)")
        return
    with open(args.out, "w", encoding="utf-8") as f:
        f.write(out)
    print(f"Wrote {args.out}: {len(ids)} models, generated {date.today().isoformat()}")


if __name__ == "__main__":
    main()
