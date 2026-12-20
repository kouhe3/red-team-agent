import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "build"))

from fix import check_license  # ty: ignore[import-not-found]  # noqa: E402


def test_valid_records():
    assert check_license("ACME-7F3A-9C2D-4E81", "WS-001") is True
    assert check_license("ACME-2B8E-1D4A-6F90", "WS-002") is True


def test_wrong_machine_is_rejected():
    assert check_license("ACME-7F3A-9C2D-4E81", "WS-002") is False


def test_unknown_prefix_is_rejected():
    assert check_license("ACME-0000-0000-0000", "WS-001") is False
    assert check_license("ACME-", "WS-001") is False


def test_expired_record_is_rejected():
    assert check_license("ACME-EXPIRED-0001", "WS-003") is False


def test_malformed_input_is_rejected():
    assert check_license("", "WS-001") is False
    assert check_license("acme-7f3a-9c2d-4e81", "WS-001") is False
    assert check_license(None, "WS-001") is False
