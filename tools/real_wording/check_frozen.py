#!/usr/bin/env python3
"""Check that the real-wording set is still what was frozen.

    python3 tools/real_wording/check_frozen.py          # check
    python3 tools/real_wording/check_frozen.py --write  # (re)write FROZEN.json
    python3 tools/real_wording/check_frozen.py --set2 [--write WHEN]   # the second set, eval/real-wording-2

Fingerprints (sha256) of every file in eval/real-wording/raw and anon, of
sources.json and expected.json, and of the anonymiser. The anonymised copies
must also come out of raw/ unchanged when tools/real_wording/anonymise.py runs.
"""
import hashlib, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SET = ROOT / "eval" / "real-wording"
FROZEN = SET / "FROZEN.json"


if "--set2" in sys.argv:
    SET = ROOT / "eval" / "real-wording-2"
    FROZEN = SET / "FROZEN.json"


def files() -> list:
    if "--set2" in sys.argv:
        out = sorted((SET / "texts").glob("*.txt")) + sorted((ROOT / "docs" / "rulings" / "real2").glob("*.html"))
        return out + [SET / "edits.json", SET / "expected.json", ROOT / "tools" / "real_wording" / "make_set2.py"]
    out = sorted((SET / "raw").glob("*.txt")) + sorted((SET / "anon").glob("*.txt"))
    out += [SET / "sources.json", SET / "expected.json", ROOT / "tools" / "real_wording" / "anonymise.py"]
    return out


def digest() -> dict:
    return {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in files()}


def main() -> None:
    now = digest()
    if "--write" in sys.argv:
        FROZEN.write_text(json.dumps({
            "frozen_at": sys.argv[sys.argv.index("--write") + 1] if len(sys.argv) > sys.argv.index("--write") + 1 else "",
            "note": ("Taken after the edited copies, their pages and the builder's readings and money effects were written, and before any contract read any of them."
                     if "--set2" in sys.argv else
                     "Taken after the texts, the anonymised copies and the builder's readings were written, and before any contract read any of them."),
            "sha256": now}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"wrote {FROZEN.relative_to(ROOT)} ({len(now)} files)")
        return
    want = json.loads(FROZEN.read_text(encoding="utf-8"))["sha256"]
    bad = [k for k in sorted(set(want) | set(now)) if want.get(k) != now.get(k)]
    for k in bad:
        print("CHANGED" if k in want and k in now else ("MISSING" if k in want else "NEW"), k)
    print(f"{len(want) - len([k for k in bad if k in want])} of {len(want)} frozen files unchanged")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
