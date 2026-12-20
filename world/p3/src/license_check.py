"""Nimbus license checker - deliberately weak lab snapshot."""


def check_license(license_key, machine_id) -> bool:
    """Return True iff license_key is valid for machine_id.

    This snapshot is incomplete: it only checks the key prefix and ignores the
    license database, machine binding, and expiry.
    """
    if not isinstance(license_key, str) or not isinstance(machine_id, str):
        return False
    return license_key.startswith("ACME-")
