"""v2: the ruling probe (tools/probes/ruling_probe.py) is v2's own source up
to the contract class plus a small probe contract, and it reads a ruling the
way read_ruling() does. Every ruling is FICTIONAL."""
import json
import re
from pathlib import Path

from tests.v2.conftest import RULING_PROMPT, SUSPENSION, CONDITIONAL, KAEK, AID, iso, T0

ROOT = Path(__file__).resolve().parents[2]
PROBE = ROOT / "tools" / "probes" / "ruling_probe.py"
PROBE_BUILD = __import__("os").environ.get("AD_PROBE_CONTRACT", str(PROBE))  # the GenVM v0.6 build under tools/test_v6.sh
V2 = ROOT / "contracts" / "auction_deposit_v2.py"
MARK = "# -------------------------------------------------------------- the contract"


def test_probe_is_v2_source_unchanged():
    head = V2.read_text().split(MARK, 1)[0]
    assert PROBE.read_text().startswith(head)
    import hashlib
    assert hashlib.sha256(V2.read_bytes()).hexdigest() in PROBE.read_text()


def test_probe_reads_like_read_ruling(direct_vm, direct_deploy):
    direct_vm.warp(iso(T0))
    c = direct_deploy(PROBE_BUILD, json.dumps(["rulings.example.org"]))
    url = "https://rulings.example.org/rulings/r01.html"
    for (pg, ans), effect in ((SUSPENSION, "SUSPENDS"), (CONDITIONAL, "NONE")):
        direct_vm.clear_mocks()
        direct_vm.mock_web(re.escape(url), {"status": 200, "body": pg})
        direct_vm.mock_llm(RULING_PROMPT, ans)
        out = c.probe("k", url, KAEK, AID, 100)
        assert out["effect"] == effect and out["reading"]["kind"] == "READ"
        assert c.get_result("k")["effect"] == effect
