#!/usr/bin/env python3
"""Publish the anonymised copies as pages the validators can open.

    python3 tools/real_wording/make_pages.py     # anon/dNN.txt -> docs/rulings/real/dNN.html
    python3 tools/real_wording/make_pages.py --set2   # eval/real-wording-2/texts -> docs/rulings/real2

One paragraph per line of the copy, nothing added inside the decision. A
short line above the court's heading says what the page is. No footer, so the
operative part (from the last «ΓΙΑ ΤΟΥΣ ΛΟΓΟΥΣ ΑΥΤΟΥΣ» to the end) is the
court's words only.
"""
import html
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "eval" / "real-wording" / "anon"
OUT = ROOT / "docs" / "rulings" / "real"
LABEL = ("Anonymised copy of a published Greek court decision, for a software test. Every name, address and number in it is "
         "fictional. Source and method: github.com/brilliantnodes/auction-deposit, eval/real-wording.")


# The first set's pages are pinned by run r1's record, so their label stays as it was (it says too much: see
# eval/real-wording/README.md). The second set's label says what the copies are.
LABEL2 = ("Fictionalised working copy of a published Greek court decision, edited for a software test (see "
          "github.com/brilliantnodes/auction-deposit, eval/real-wording-2): names, land-registry codes and auction codes "
          "are fictional, and the court's order has been edited to print the land-registry code and some auction details.")


def main() -> None:
    src, out, label, title = SRC, OUT, LABEL, "Anonymised court decision"
    if "--set2" in sys.argv:
        src, out, label, title = ROOT / "eval" / "real-wording-2" / "texts", ROOT / "docs" / "rulings" / "real2", LABEL2, "Fictionalised court decision (test copy)"
    write(src, out, label, title)


def write(SRC, OUT, LABEL, TITLE) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for f in sorted(SRC.glob("d*.txt")):
        lines = f.read_text(encoding="utf-8").split("\n")
        body = "\n".join(f"<p>{html.escape(x)}</p>" for x in lines)
        (OUT / f"{f.stem}.html").write_text(f"""<!DOCTYPE html>
<html lang="el">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<title>{TITLE} {f.stem}</title>
<style>body{{max-width:46rem;margin:2rem auto;padding:0 1rem;font:16px/1.5 Georgia,serif}} .label{{font:13px/1.4 sans-serif;color:#555;border-bottom:1px solid #ccc;padding-bottom:.5rem}}</style>
</head>
<body>
<p class="label">{html.escape(LABEL)}</p>
{body}
</body>
</html>
""", encoding="utf-8")
        print(f.stem, len(lines), "lines")


if __name__ == "__main__":
    main()
