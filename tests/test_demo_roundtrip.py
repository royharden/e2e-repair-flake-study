"""Drive the shipped demo writer, verifier, and admit refusal."""

import json
import tempfile
import unittest
from pathlib import Path

from m19.admission import validate_packet
from m19.admission.attestation import inspect_attestation
from m19.demo_engine import build_demo_scenario
from m19.demo_pipeline import prepare_demo_run
from m19.demo_report import verify_demo_report, write_demo_report

ROOT = Path(__file__).resolve().parents[1]


class DemoRoundTrip(unittest.TestCase):
    def test_write_then_verify_same_digest_and_admit_refuses_go(self) -> None:
        digests = []
        with tempfile.TemporaryDirectory() as raw:
            parent = Path(raw)
            for name in ("report-a", "report-b"):
                written = write_demo_report(
                    prepare_demo_run(build_demo_scenario()), parent / name
                )
                digest = written["manifest_sha256"]
                verified = verify_demo_report(
                    parent / name, expected_manifest_sha256=digest
                )
                self.assertEqual(verified["manifest_sha256"], digest)
                self.assertEqual(verified["status"], "CONSISTENT_AUTHORED_ARTIFACTS")
                self.assertFalse(verified["execution_authorized"])
                digests.append(digest)
        self.assertEqual(len(digests), 2)
        self.assertTrue(all(len(item) == 64 for item in digests))

        packet = json.loads((ROOT / "admission.json").read_text(encoding="utf-8"))
        gate_a = inspect_attestation(packet).as_dict()
        gate_b = validate_packet(None, "B").as_dict()
        for gate in (gate_a, gate_b):
            self.assertNotEqual(gate["status"], "GO")
            self.assertNotEqual(gate["authority_decision"], "GO")
            self.assertFalse(gate["execution_authorized"])
            self.assertNotIn("GO", gate["status"])


if __name__ == "__main__":
    unittest.main()
