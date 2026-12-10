# Copyright (c) 2026 Ivan Dmytrenko (https://github.com/dmitrenkoivan/iban-validator)
# SPDX-License-Identifier: Apache-2.0
"""Core ISO 13616 IBAN validation and ISO 7064 Mod 97-10 calculation."""

from __future__ import annotations

from dataclasses import dataclass
import re

_MIN_IBAN_LENGTH = 15
_MAX_IBAN_LENGTH = 34
_IBAN_PATTERN = re.compile(r"^[A-Z]{2}[0-9]{2}[A-Z0-9]{11,30}$")

# Official SWIFT ISO 13616 IBAN Registry country lengths (alphabetical by ISO 3166-1 alpha-2).
COUNTRY_IBAN_LENGTHS: dict[str, int] = {
    "AD": 24,  # Andorra
    "AE": 23,  # United Arab Emirates
    "AL": 28,  # Albania
    "AO": 25,  # Angola
    "AT": 20,  # Austria
    "AZ": 28,  # Azerbaijan
    "BA": 20,  # Bosnia and Herzegovina
    "BE": 16,  # Belgium
    "BG": 22,  # Bulgaria
    "BH": 22,  # Bahrain
    "BI": 27,  # Burundi
    "BR": 29,  # Brazil
    "BY": 28,  # Belarus
    "CH": 21,  # Switzerland
    "CR": 22,  # Costa Rica
    "CY": 28,  # Cyprus
    "CZ": 24,  # Czechia
    "DE": 22,  # Germany
    "DJ": 27,  # Djibouti
    "DK": 18,  # Denmark
    "DO": 28,  # Dominican Republic
    "EE": 20,  # Estonia
    "EG": 29,  # Egypt
    "ES": 24,  # Spain
    "FI": 18,  # Finland
    "FK": 18,  # Falkland Islands
    "FO": 18,  # Faroe Islands
    "FR": 27,  # France (incl. overseas territories)
    "GB": 22,  # United Kingdom (incl. GG, IM, JE)
    "GE": 22,  # Georgia
    "GI": 23,  # Gibraltar
    "GL": 18,  # Greenland
    "GR": 27,  # Greece
    "GT": 28,  # Guatemala
    "HN": 28,  # Honduras
    "HR": 21,  # Croatia
    "HU": 28,  # Hungary
    "IE": 22,  # Ireland
    "IL": 23,  # Israel
    "IQ": 23,  # Iraq
    "IS": 26,  # Iceland
    "IT": 27,  # Italy
    "JO": 30,  # Jordan
    "KW": 30,  # Kuwait
    "KZ": 20,  # Kazakhstan
    "LB": 28,  # Lebanon
    "LC": 32,  # Saint Lucia
    "LI": 21,  # Liechtenstein
    "LT": 20,  # Lithuania
    "LU": 20,  # Luxembourg
    "LV": 21,  # Latvia
    "LY": 25,  # Libya
    "MC": 27,  # Monaco
    "MD": 24,  # Moldova
    "ME": 22,  # Montenegro
    "MK": 19,  # North Macedonia
    "MN": 20,  # Mongolia
    "MR": 27,  # Mauritania
    "MT": 31,  # Malta
    "MU": 30,  # Mauritius
    "NI": 28,  # Nicaragua
    "NL": 18,  # Netherlands
    "NO": 15,  # Norway
    "OM": 23,  # Oman
    "PK": 24,  # Pakistan
    "PL": 28,  # Poland
    "PS": 29,  # Palestine
    "PT": 25,  # Portugal
    "QA": 29,  # Qatar
    "RO": 24,  # Romania
    "RS": 22,  # Serbia
    "RU": 33,  # Russia
    "SA": 24,  # Saudi Arabia
    "SC": 31,  # Seychelles
    "SD": 18,  # Sudan
    "SE": 24,  # Sweden
    "SI": 19,  # Slovenia
    "SK": 24,  # Slovakia
    "SM": 27,  # San Marino
    "SO": 23,  # Somalia
    "ST": 25,  # Sao Tome and Principe
    "SV": 28,  # El Salvador
    "TL": 23,  # Timor-Leste
    "TN": 24,  # Tunisia
    "TR": 26,  # Turkey
    "UA": 29,  # Ukraine
    "VA": 22,  # Vatican City
    "VG": 24,  # British Virgin Islands
    "XK": 20,  # Kosovo
    "YE": 30,  # Yemen
    "ZA": 22,  # South Africa
}


@dataclass(frozen=True)
class ValidationResult:
    """Structured result of an IBAN validation check."""

    iban: str
    is_valid: bool
    country_code: str | None
    check_digits: str | None
    bban: str | None
    expected_check_digits: str | None
    errors: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        """Return a JSON-serializable representation of the result."""
        return {
            "iban": self.iban,
            "is_valid": self.is_valid,
            "country_code": self.country_code,
            "check_digits": self.check_digits,
            "bban": self.bban,
            "expected_check_digits": self.expected_check_digits,
            "errors": list(self.errors),
        }


def normalize_iban(raw: str) -> str:
    """Remove all whitespace and uppercase the candidate IBAN."""
    if not isinstance(raw, str):
        raise TypeError("IBAN must be a string")
    return "".join(raw.split()).upper()


def format_iban(raw: str) -> str:
    """Format an IBAN in standard 4-character groups for human display."""
    normalized = normalize_iban(raw)
    return " ".join(normalized[i : i + 4] for i in range(0, len(normalized), 4))


def _to_numeric_stream(rearranged: str) -> str:
    return "".join(str(ord(ch) - 55) if ch.isalpha() else ch for ch in rearranged)


def compute_check_digits(country_code: str, bban: str) -> str:
    """Compute the 2-digit ISO 7064 Mod 97-10 check digits for country + BBAN."""
    cc = normalize_iban(country_code)
    normalized_bban = normalize_iban(bban)
    if not (len(cc) == 2 and cc.isascii() and cc.isalpha()):
        raise ValueError("Country code must be 2 ASCII letters")
    if not (
        11 <= len(normalized_bban) <= 30
        and normalized_bban.isascii()
        and normalized_bban.isalnum()
    ):
        raise ValueError("BBAN must be 11-30 ASCII alphanumeric characters")

    numeric = int(_to_numeric_stream(f"{normalized_bban}{cc}00"))
    check = 98 - (numeric % 97)
    return f"{check:02d}"


def validate_iban(raw: str) -> ValidationResult:
    """Validate a candidate IBAN against ISO 13616 format and Mod 97-10."""
    normalized = normalize_iban(raw)
    errors: list[str] = []

    if not (_MIN_IBAN_LENGTH <= len(normalized) <= _MAX_IBAN_LENGTH):
        errors.append(
            f"Invalid length: expected {_MIN_IBAN_LENGTH}-{_MAX_IBAN_LENGTH} characters, "
            f"got {len(normalized)}"
        )
        return ValidationResult(
            iban=normalized,
            is_valid=False,
            country_code=None,
            check_digits=None,
            bban=None,
            expected_check_digits=None,
            errors=tuple(errors),
        )

    country_code = normalized[:2]
    check_digits = normalized[2:4]
    bban = normalized[4:]

    if not (country_code.isascii() and country_code.isalpha()):
        errors.append(f"Invalid country code '{country_code}': must be 2 ASCII letters")
    elif country_code in COUNTRY_IBAN_LENGTHS:
        expected_len = COUNTRY_IBAN_LENGTHS[country_code]
        if len(normalized) != expected_len:
            errors.append(
                f"Invalid length for {country_code}: expected {expected_len}, "
                f"got {len(normalized)}"
            )

    if not (check_digits.isascii() and check_digits.isdigit()):
        errors.append(f"Invalid check digits '{check_digits}': must be 2 ASCII digits")

    if not (bban.isascii() and bban.isalnum()):
        errors.append(f"Invalid BBAN '{bban}': must be ASCII alphanumeric characters")

    expected_check_digits: str | None = None
    if _IBAN_PATTERN.match(normalized):
        expected_check_digits = compute_check_digits(country_code, bban)
        rearranged = f"{bban}{country_code}{check_digits}"
        remainder = int(_to_numeric_stream(rearranged)) % 97
        if remainder != 1:
            errors.append(
                f"Invalid check digits: expected {expected_check_digits}, got {check_digits}"
            )

    return ValidationResult(
        iban=normalized,
        is_valid=len(errors) == 0,
        country_code=country_code,
        check_digits=check_digits,
        bban=bban,
        expected_check_digits=expected_check_digits,
        errors=tuple(errors),
    )


def is_valid_iban(raw: str) -> bool:
    """Return True if the candidate IBAN is valid according to ISO 13616."""
    return validate_iban(raw).is_valid
