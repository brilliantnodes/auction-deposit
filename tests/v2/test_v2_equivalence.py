"""v2 with hold 0 and no land-registry code is v1.1. Opened with v1.1's
arguments (or with v2's at their defaults), an auction on v2 has the same
terms and digest as on v1.1, and the same readings give the same state, log,
payouts and claims, step by step. (The whole v1.1 suite also runs unchanged
against v2: AD_CONTRACT=contracts/auction_deposit_v2.py pytest tests/direct.)
"""
import json
import os
import re
from pathlib import Path

import pytest

from tests.direct.test_auction_deposit import (AID, C, CLOSE, DEP, HOST, PROMPT, PROP, REFUND_BY, T0, URL, BALANCE_S,
                                               iso, rec)
from tests.direct.conftest import to_hex

V11 = os.environ.get("AD11_CONTRACT", "contracts/auction_deposit.py")   # tools/test_v6.sh points these at the GenVM v0.6 builds
V2 = os.environ.get("AD2_CONTRACT", "contracts/auction_deposit_v2.py")
GOLDEN = Path(__file__).resolve().parents[2] / "examples" / "equivalence" / "v11-outputs.json"
# The golden file is v1.1's own output for these scenarios (written by this test
# with UPDATE_GOLDEN=1 on contracts/auction_deposit.py). v1.1 and v2 must both match it.
TERMS = [AID, PROP, URL, DEP, C, CLOSE, BALANCE_S, REFUND_BY]

SCENARIOS = {
    "paid": [(rec("Completed", "B-102", "Pending"), CLOSE + 100), (rec("Completed", "B-102", "Pending"), CLOSE + 100 + C),
             (rec("Completed", "B-102", "Paid in full"), CLOSE + 3000), (rec("Completed", "B-102", "Paid in full"), CLOSE + 3000 + C)],
    "defaulted": [(rec("Completed", "B-101", "Pending"), CLOSE + 100), (rec("Completed", "B-101", "Pending"), CLOSE + 100 + C),
                  (rec("Completed", "B-101", "Buyer in default"), CLOSE + 3000), (rec("Completed", "B-101", "Buyer in default"), CLOSE + 3000 + C)],
    "suspended after the win": [(rec("Completed", "B-103", "Pending"), CLOSE + 100), (rec("Completed", "B-103", "Pending"), CLOSE + 100 + C),
                                (rec("Suspended by court order"), CLOSE + 3000), (rec("Suspended by court order"), CLOSE + 3000 + C)],
    "cancelled": [(rec("Cancelled"), CLOSE + 100), (rec("Cancelled"), CLOSE + 100 + C)],
    "never confirmed": [(rec("Completed", "B-102", "Pending"), CLOSE + 100), ("settle", REFUND_BY + 1800)],
    "payment window missed": [(rec("Completed", "B-102", "Pending"), CLOSE + 100), (rec("Completed", "B-102", "Pending"), CLOSE + 100 + C),
                              ("settle", CLOSE + 100 + C + BALANCE_S + 1800)],
}


def run(vm, deploy, alice, bob, charlie, path, steps, v2_defaults):
    vm.warp(iso(T0))
    c = deploy(path, json.dumps([HOST, "records.example.net"]), C)
    vm.sender = alice
    a = c.open_auction(*TERMS, "", 100, 0, 0, "registration") if v2_defaults else c.open_auction(*TERMS)
    out = [a]
    for who, code in ((bob, "B-101"), (charlie, "B-102"), (bytes.fromhex("44" * 20), "B-103")):
        vm.warp(iso(T0 + 300))
        vm.sender, vm.value = who, DEP
        out.append(c.deposit("1", code, a["digest"]))
        vm.value = 0
    for step, at in steps:
        vm.clear_mocks()
        vm.warp(iso(at))
        vm.sender = bytes.fromhex("55" * 20)
        if step == "settle":
            out.append(c.settle("1"))
        else:
            vm.mock_web(re.escape(URL), {"status": 200, "body": step[0]})
            vm.mock_llm(PROMPT, step[1])
            out.append(c.read_record("1"))
    claims = [c.get_claimable(to_hex(w)) for w in (alice, bob, charlie, bytes.fromhex("44" * 20))]
    return out, claims, c.totals()


CASES = [(V11, False), (V2, False), (V2, True)]


@pytest.mark.parametrize("name", list(SCENARIOS))
@pytest.mark.parametrize("path,v2_defaults", CASES, ids=["v1.1", "v2, v1.1 arguments", "v2, v2 arguments at their defaults"])
def test_same_outputs_step_by_step(direct_vm, direct_deploy, direct_alice, direct_bob, direct_charlie, name, path, v2_defaults):
    got = json.loads(json.dumps(run(direct_vm, direct_deploy, direct_alice, direct_bob, direct_charlie, path, SCENARIOS[name], v2_defaults)))
    if os.environ.get("UPDATE_GOLDEN") and path == V11:
        g = json.loads(GOLDEN.read_text()) if GOLDEN.exists() else {}
        g[name] = got
        GOLDEN.parent.mkdir(parents=True, exist_ok=True)
        GOLDEN.write_text(json.dumps(g, indent=1, sort_keys=True))
    want = json.loads(GOLDEN.read_text())[name]
    assert got == want
    last = got[0][-1].get("auction", got[0][-1])
    assert "hold" not in last and got[0][0]["digest"] == want[0][0]["digest"]
