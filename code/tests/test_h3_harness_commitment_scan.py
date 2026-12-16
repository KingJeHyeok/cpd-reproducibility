"""Check the commitment exemption in the committed output scan."""

import json
from subprocess import CompletedProcess
import unittest
from unittest.mock import patch

from analysis.cpd import h3_harness as gate


ATTACK = range(3800000000000, 3800000000400)
CLEAN = range(3800000000400, 3800000002000)
PAYLOAD = "cpd-h3-test/v1\nattack=3800000000000:3800000000400\nclean=3800000000400:3800000002000\n"
LITERAL = json.dumps(PAYLOAD).encode("ascii")
OUTPUT = "analysis/cpd/out/sample.json"


class H3CommitmentScan(unittest.TestCase):
    def scan(self, data, name=OUTPUT, *, grep_hit=True):
        def git(*args, **kwargs):
            if args[0] == "grep":
                if grep_hit:
                    return CompletedProcess(args, 0, f"HEAD:{name}\0".encode("ascii"))
                return CompletedProcess(args, 1, b"")
            self.assertEqual(args[0], "ls-tree")
            return CompletedProcess(args, 0, f"{name}\0".encode("ascii"))

        with patch.object(gate, "git", side_effect=git), patch.object(gate, "committed", return_value=data):
            gate.verify_committed_outputs("HEAD", ATTACK, CLEAN)

    def assert_blocked(self, data, name=OUTPUT, *, grep_hit=True):
        with self.assertRaises(gate.GateError) as caught:
            self.scan(data, name, grep_hit=grep_hit)
        self.assertEqual(str(caught.exception), f"Committed output contains a TEST interval index: {name}")

    def test_exact_payload_literal_passes(self):
        self.scan(LITERAL)

    def test_real_index_elsewhere_in_same_file_is_blocked(self):
        for index in (b"3800000000001", b"3800000000401"):
            for field in (b'"index":' + index, b'"' + index + b'":0'):
                with self.subTest(index=index, field=field):
                    self.assert_blocked(b'{"commitment_payload":' + LITERAL + b',' + field + b'}')

    def test_index_directly_adjacent_to_literal_is_blocked(self):
        index = b"3800000000001"
        for data in (index + LITERAL + b"9", b"9" + LITERAL + index):
            with self.subTest(data=data):
                self.assert_blocked(data)

    def test_lone_boundary_is_blocked(self):
        for boundary in (b"3800000000000", b"3800000000400"):
            with self.subTest(boundary=boundary):
                self.assert_blocked(boundary)

    def test_altered_payload_is_blocked(self):
        altered = (
            LITERAL.replace(b"3800000000400", b"3800000000401", 1),
            json.dumps(PAYLOAD.removesuffix("clean=3800000000400:3800000002000\n")).encode("ascii"),
        )
        for literal in altered:
            with self.subTest(literal=literal):
                self.assert_blocked(literal)

    def test_raw_payload_is_blocked(self):
        self.assert_blocked(PAYLOAD.encode("ascii"))

    def test_utf16_log_index_is_blocked(self):
        self.assert_blocked("index=3800000000401".encode("utf-16"), "analysis/cpd/out/sample.log", grep_hit=False)

    def test_check_commitment_accepts_only_matching_digest(self):
        gate.check_commitment(gate.COMMITMENT)
        with self.assertRaisesRegex(gate.GateError, "The TEST interval commitment does not match"):
            gate.check_commitment("0" * 64)
