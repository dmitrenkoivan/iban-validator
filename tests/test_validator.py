# Copyright (c) 2026 Ivan Dmytrenko (https://github.com/dmitrenkoivan/iban-validator)
# SPDX-License-Identifier: Apache-2.0
"""Unit tests for the ISO 13616 IBAN validator."""

from __future__ import annotations

import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from iban_validator import (
    compute_check_digits,
    format_iban,
    is_valid_iban,
    validate_iban,
)
from iban_validator.cli import main


class TestIbanValidator(unittest.TestCase):
    def test_valid_public_ibans(self) -> None:
        valid_ibans = [
            "NL91ABNA0417164300",             # Netherlands
            "DE89370400440532013000",         # Germany
            "GB29NWBK60161331926819",         # United Kingdom
            "FR1420041010050500013M02606",    # France
            "UA213223130000026007233566001",  # Ukraine
            "NO9386011117947",                # Norway (15 chars, shortest)
            "AD1400080001001234567890",       # Andorra
            "SA4420000001234567891234",       # Saudi Arabia
            "RS35105008123123123173",         # Serbia
            "TR190006200009112345678901",     # Turkey
        ]
        for code in valid_ibans:
            with self.subTest(iban=code):
                res = validate_iban(code)
                self.assertTrue(res.is_valid, msg=res.errors)
                self.assertTrue(is_valid_iban(code))

    def test_normalizes_spaces_and_lowercase(self) -> None:
        res = validate_iban(" nl91 abna 0417 1643 00 \n")
        self.assertTrue(res.is_valid)
        self.assertEqual(res.iban, "NL91ABNA0417164300")
        self.assertEqual(res.country_code, "NL")
        self.assertEqual(res.check_digits, "91")
        self.assertEqual(res.bban, "ABNA0417164300")
        self.assertEqual(format_iban(res.iban), "NL91 ABNA 0417 1643 00")

    def test_invalid_check_digits_reports_expected(self) -> None:
        res = validate_iban("NL90ABNA0417164300")
        self.assertFalse(res.is_valid)
        self.assertEqual(res.check_digits, "90")
        self.assertEqual(res.expected_check_digits, "91")
        self.assertTrue(any("expected 91, got 90" in e for e in res.errors))

    def test_country_specific_length_validation(self) -> None:
        res = validate_iban("NL91ABNA041716430")  # 17 chars instead of 18
        self.assertFalse(res.is_valid)
        self.assertTrue(any("Invalid length for NL: expected 18, got 17" in e for e in res.errors))

        res_tr = validate_iban("TR19000620000911234567890")  # 25 chars instead of 26
        self.assertFalse(res_tr.is_valid)
        self.assertTrue(any("Invalid length for TR: expected 26, got 25" in e for e in res_tr.errors))

    def test_general_length_bounds(self) -> None:
        for bad in ("", "NL91ABNA", "NL91" + "0" * 31):
            with self.subTest(iban=bad):
                res = validate_iban(bad)
                self.assertFalse(res.is_valid)
                self.assertTrue(any("Invalid length" in e for e in res.errors))

    def test_rejects_non_ascii_homoglyphs(self) -> None:
        res = validate_iban("NІ91ABNA0417164300")  # Cyrillic 'І'
        self.assertFalse(res.is_valid)
        self.assertTrue(any("Invalid country code" in e for e in res.errors))

    def test_compute_check_digits(self) -> None:
        self.assertEqual(compute_check_digits("NL", "ABNA0417164300"), "91")
        self.assertEqual(compute_check_digits("UA", "3223130000026007233566001"), "21")


class TestIbanCli(unittest.TestCase):
    def test_cli_json_and_exit_codes(self) -> None:
        stdout = io.StringIO()
        with patch("sys.stdout", stdout):
            code = main(["NL91ABNA0417164300", "NL90ABNA0417164300", "--json"])
        self.assertEqual(code, 1)
        payload = json.loads(stdout.getvalue())
        self.assertEqual(len(payload), 2)
        self.assertTrue(payload[0]["is_valid"])
        self.assertFalse(payload[1]["is_valid"])

    def test_cli_file_input(self) -> None:
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as tmp:
            tmp.write("# Public sample IBANs\nNL91 ABNA 0417 1643 00\nDE89370400440532013000\n")
            tmp_path = tmp.name

        try:
            stdout = io.StringIO()
            with patch("sys.stdout", stdout):
                code = main(["--file", tmp_path])
            self.assertEqual(code, 0)
            self.assertIn("NL91ABNA0417164300", stdout.getvalue())
            self.assertIn("VALID", stdout.getvalue())
        finally:
            Path(tmp_path).unlink(missing_ok=True)


if __name__ == "__main__":
    unittest.main()
