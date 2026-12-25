#!/usr/bin/env python3
"""Automated Paddle AUP lexical compliance auditor for kraft-docket-site.

Verifies:
1. ZERO occurrences of banned financial-advisory / trading-signal / bespoke-consulting terms.
2. Any mention of "investment advice" appears ONLY inside explicit legal negation disclaimers
   (e.g., "Not Investment, Financial, or Legal Advice" or "does not provide investment advice").
3. Mandatory Paddle onboarding pages exist (terms.html, privacy.html, refund.html, pricing.html, contact.html).
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

SITE_ROOT = Path(__file__).resolve().parent.parent

HARD_BANNED_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("trading signal(s)", re.compile(r"\btrading\s+signals?\b", re.I)),
    ("alpha (standalone)", re.compile(r"\balpha\b", re.I)),
    ("stock pick(s)", re.compile(r"\bstock\s+picks?\b", re.I)),
    ("buy/sell recommendation", re.compile(r"\bbuy\s*/\s*sell(?:\s+recommendations?)?\b", re.I)),
    ("buy/sell signal/rating", re.compile(r"\b(?:buy|sell)\s+(?:recommendation|rating|signal)s?\b", re.I)),
    ("bond recommendation", re.compile(r"\bbond\s+recommendations?\b", re.I)),
    ("bespoke consulting", re.compile(r"\bbespoke\s+consulting\b", re.I)),
    ("guaranteed returns", re.compile(r"\bguaranteed\s+returns?\b", re.I)),
    ("trade idea(s)", re.compile(r"\btrade\s+ideas?\b", re.I)),
    ("investment strategy/strategies", re.compile(r"\binvestment\s+strateg(?:y|ies)\b", re.I)),
]

INV_ADVICE_RE = re.compile(r".{0,150}\binvestment\s+advice\b.{0,40}", re.I | re.S)
NEGATION_OK_RE = re.compile(
    r"(?:not\s+(?:provide\s+)?investment|"
    r"(?:does|do)\s+not\s+(?:provide|constitute|include)[^\n;]{0,110}investment|"
    r"nothing\s+[^\n;]{0,120}constitutes\s+investment|"
    r"not\s+investment,\s+financial)",
    re.I,
)

REQUIRED_FILES = [
    "CNAME",
    "index.html",
    "pricing.html",
    "methodology.html",
    "dossiers/index.html",
    "terms.html",
    "privacy.html",
    "refund.html",
    "contact.html",
    "robots.txt",
    "sitemap.xml",
    "llms.txt",
]


def strip_html(text: str) -> str:
    return re.sub(r"<[^>]+>", " ", text)


def run_audit(root: Path = SITE_ROOT) -> int:
    failures: list[str] = []

    for rel in REQUIRED_FILES:
        if not (root / rel).is_file():
            failures.append(f"MISSING REQUIRED FILE: {rel}")

    checked_files = 0
    negated_disclaimers = 0
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        if path.suffix.lower() not in {".html", ".txt", ".xml", ".md"}:
            continue
        if "scripts" in path.parts or ".git" in path.parts:
            continue
        checked_files += 1
        raw = path.read_text(encoding="utf-8", errors="replace")
        plain = re.sub(r"\s+", " ", strip_html(raw))
        rel = str(path.relative_to(root))

        for label, pat in HARD_BANNED_PATTERNS:
            for m in pat.finditer(plain):
                failures.append(f"BANNED TERM [{label}] in {rel}: ...{m.group(0)}...")

        for m in INV_ADVICE_RE.finditer(plain):
            ctx = m.group(0)
            if NEGATION_OK_RE.search(ctx):
                negated_disclaimers += 1
            else:
                failures.append(f"UNNEGATED 'investment advice' in {rel}: ...{ctx}...")

    print(
        f"Paddle AUP Lexical Audit — checked {checked_files} site files, "
        f"{negated_disclaimers} explicit non-advice disclaimers verified, "
        f"{len(failures)} violation(s)."
    )
    for f in failures:
        print("  FAIL:", f)
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(run_audit())
