"""
Hybrid signature profile (experimental, phase P1 of docs/post-quantum.md):
replays vectors H-001 to H-011 of the verifier at a pinned commit and prints
one JSON object. Run by eval/run.py in a separate process whose PYTHONPATH
puts that commit first, so it never mixes with the pinned release.
"""

import base64
import json
from pathlib import Path
from types import SimpleNamespace

import gravit_verifier
from gravit_verifier.hybrid import (
    HybridTrustRoot,
    hybrid_exclusion_reason,
    log_root_rejection_reason,
    verify_hybrid_registry_signatures,
)
from gravit_verifier.registry import RegistryError

root = Path(gravit_verifier.__file__).resolve().parent.parent
v = json.loads((root / "tests" / "golden" / "hybrid_vectors.json").read_text())
ed = base64.b64decode(v["verifier"]["public_key"])
ml = base64.b64decode(v["verifier"]["public_key_mldsa"])
rows = []
for t in v["record_vectors"]:
    got = hybrid_exclusion_reason(ed, ml, v["artifact_id"], SimpleNamespace(**t["record"]))
    rows.append({"id": t["id"], "object": "Evidence Record", "case": t["description"],
                 "expected": t["expected_reason"] or "admitted", "got": got or "admitted"})
trust_root = HybridTrustRoot.from_bytes(v["trust_root"].encode())
for t in v["registry_vectors"]:
    try:
        got = verify_hybrid_registry_signatures(v["registry"].encode(), t["signatures"], trust_root)
    except RegistryError:
        got = None
    show = lambda s: "accepted" if s else "rejected"
    rows.append({"id": t["id"], "object": "Verifier Registry", "case": t["description"],
                 "expected": show(t["expected_signers"]), "got": show(got), "match": got == t["expected_signers"]})
slh = base64.b64decode(v["log_root_public_key_slhdsa"])
for t in v["log_root_vectors"]:
    got = log_root_rejection_reason(slh, t["log_root"], t["signature"])
    rows.append({"id": t["id"], "object": "Daily log root", "case": t["description"],
                 "expected": t["expected_reason"] or "sealed", "got": got or "sealed"})
for r in rows:
    r.setdefault("match", r["expected"] == r["got"])
print(json.dumps({"vectors": rows}))
