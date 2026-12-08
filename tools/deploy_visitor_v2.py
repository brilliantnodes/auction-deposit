#!/usr/bin/env python3
"""Deploy the AuctionDeposit v2 contract used by the "Try it yourself" page's v2 stories on GenLayer Studio.

    LIVE_KEY_DIR=/home/claude/ic-keys-auctiondeposit /home/claude/live-venv/bin/python tools/deploy_visitor_v2.py [key file tag] > examples/try/<record>.json

The first v2 visitor contract (0xDA9A…2835, 6 Dec 2026) used the tag ad-visitor-v2; the one deployed after the audit of
7 Dec 2026 uses ad-visitor-v2c (record: examples/try/visitor-v2c-deploy.json); the one after the second audit
(0xe5E3…a455, 8 Dec 2026) uses ad-visitor-v2e (record: examples/try/visitor-v2e-deploy.json); the one for contract v2.1, after
the third audit (0xD662…0262, 8 Dec 2026), uses ad-visitor-v21 (record: examples/try/visitor-v21-deploy.json).

The v2 source as committed, deployed with the GitHub Pages host as its only record and ruling host and a
60-second minimum confirmation (the v1.1 visitor contract is tools/deploy_visitor.py). Since late
November 2026 Studio needs a fee distribution, so this goes through tools/studio.py. The throwaway
deployer key is kept outside the repository and never printed.
"""
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import studio as S  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
HOSTS = ["brilliantnodes.github.io"]
CODE = ROOT / "contracts" / "auction_deposit_v2.py"


def main():
    S.make_accounts(sys.argv[1] if len(sys.argv) > 1 else "ad-visitor-v2", ["deployer"], fund=10)
    tx, addr, res = S.deploy("deployer", CODE.read_text(), [json.dumps(HOSTS), 60, json.dumps(HOSTS)])
    rules = S.view(addr, "get_rules", [])
    print(json.dumps({"address": addr, "deploy_tx": tx, "status": res.get("status"), "execution": res.get("execution"),
                      "code_sha256": hashlib.sha256(CODE.read_bytes()).hexdigest(), "record_hosts": rules["record_hosts"],
                      "ruling_hosts": rules["v2"]["ruling_hosts"], "min_confirm_seconds": rules["min_confirm_seconds"]}))


if __name__ == "__main__":
    main()
