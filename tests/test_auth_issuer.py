from src.core import auth


def test_check_iss_accepts_configured_realm_case_insensitively():
    assert auth.check_iss(auth.REALM_URL) is True
    assert auth.check_iss(auth.REALM_URL.upper()) is True


def test_check_iss_rejects_other_issuer():
    assert auth.check_iss("https://evil.example/auth/realms/sunbird") is False
    assert auth.check_iss("") is False
