# IBAN Validator (ISO 13616)

A lightweight, zero-dependency Python library and CLI tool for validating **International Bank Account Numbers (IBAN)** according to **ISO 13616** and **ISO 7064 (Mod 97-10)**.

## Business & Market Context

IBAN validation is a core pre-payment and onboarding control across European and international financial infrastructure:
- **SEPA & Cross-Border Payments:** Prevents rejected SCT/SDD payment instructions and costly repair fees.
- **Brokerage & Custody:** Validates client bank details during KYC onboarding, dividend/coupon payouts, and cash withdrawals.
- **Ukraine & EU Integration:** Ukraine uses 29-character IBANs (`UA`) alongside SEPA countries (`NL`, `DE`, `FR`, `PL`, etc.).

## IBAN Format (ISO 13616)

```text
N L   9 1   A B N A 0 4 1 7 1 6 4 3 0 0
└┬┘   └┬┘   └─────────────┬─────────────┘
 │     │                  └─ BBAN: Basic Bank Account Number (bank + branch + account, up to 30 chars)
 │     └──────────────────── Check digits (2 digits, ISO 7064 Mod 97-10)
 └────────────────────────── Country code (2 uppercase letters, ISO 3166-1 alpha-2)
```

## How the IBAN Check Works (Step-by-Step)

When validating a candidate IBAN (for example, `NL91 ABNA 0417 1643 00`), the validator performs six steps:

1. **Normalize the input:** Remove all whitespace (spaces are common in print/UI formatting) and convert letters to uppercase (`"NL91ABNA0417164300"`).
2. **Verify length:** Check that the length is between 15 and 34 characters, and—for known countries (such as `NL = 18`, `DE = 22`, `GB = 22`, `UA = 29`)—matches the exact national IBAN length.
3. **Validate character classes (ASCII-only):**
   - **Country code (positions 1–2):** 2 uppercase ASCII letters (`A–Z`).
   - **Check digits (positions 3–4):** 2 ASCII digits (`0–9`).
   - **BBAN (positions 5+):** Uppercase ASCII alphanumeric characters (`A–Z`, `0–9`).
4. **Rearrange the string:** Move the first 4 characters (country code + check digits) to the end of the IBAN (`ABNA0417164300NL91`).
5. **Convert letters to numbers:** Replace each letter `A–Z` with `10–35` (`A = 10`, `B = 11`, ..., `L = 21`, `N = 23`, ..., `Z = 35`), keeping digits `0–9` unchanged.
6. **Apply Mod 97-10:** Interpret the resulting digit string as an integer and compute `integer % 97`.
   - If the remainder is **`1`**, the IBAN is **VALID**.
   - Otherwise it is **INVALID** (and the validator also computes the expected 2-digit check value using `98 - (mod 97 with "00")`).

## Quickstart

### Run CLI directly

```bash
PYTHONPATH=src python3 -m iban_validator "NL91 ABNA 0417 1643 00" DE89370400440532013000 UA213223130000026007233566001
```

Validate a list of IBANs from a file with JSON output:

```bash
PYTHONPATH=src python3 -m iban_validator --file sample_ibans.txt --json
```

### Use as a Python library

```python
from iban_validator import format_iban, is_valid_iban, validate_iban

assert is_valid_iban("NL91 ABNA 0417 1643 00") is True
print(format_iban("NL91ABNA0417164300"))  # NL91 ABNA 0417 1643 00

result = validate_iban("NL90ABNA0417164300")
print(result.is_valid)               # False
print(result.expected_check_digits)  # '91'
print(result.errors)                 # ('Invalid check digits: expected 91, got 90',)
```

### Run tests

```bash
python3 -m unittest discover -s tests -v
```

## Related Projects

- [iban-bank-lookup](https://github.com/dmitrenkoivan/iban-bank-lookup) — Live IBAN bank/BIC/EDRPOU lookup via OpenIBAN & NBU (`bank.gov.ua`)
- [ua-bank-lookup](https://github.com/dmitrenkoivan/ua-bank-lookup) — Live Ukrainian bank lookup via NBU (`bank.gov.ua`)
- [nbu-fx-rates](https://github.com/dmitrenkoivan/nbu-fx-rates) — Live NBU (`bank.gov.ua`) official exchange rates importer (EN/UA)
- [isin-validator](https://github.com/dmitrenkoivan/isin-validator) — Python library & CLI for ISO 6166 ISIN validation
- [isin-enricher](https://github.com/dmitrenkoivan/isin-enricher) — Live ISIN enrichment via OpenFIGI & GLEIF APIs (no local database)
- [iban-validation-scripts](https://github.com/dmitrenkoivan/iban-validation-scripts) — Minimal IBAN validators in 9 languages (all countries + per-country)
- [isin-validation-scripts](https://github.com/dmitrenkoivan/isin-validation-scripts) — Single-file ISIN validators in 9 languages (Python, JS, HTML, PHP, C#, C++, Java, Go, VBA)

## License & Legal Notice

Released under the [Apache-2.0 License](./LICENSE) (see [NOTICE](./NOTICE) for required attribution to Ivan Dmytrenko and this repository). Implements the public ISO 13616 / ISO 7064 (Mod 97-10) algorithm and public country-length metadata without redistributing any proprietary SWIFT directories. Provided as-is for engineering and reference use.
