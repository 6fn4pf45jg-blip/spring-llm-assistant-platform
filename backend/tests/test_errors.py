from app.core.errors import public_error


def test_public_error_redacts_configured_secrets(monkeypatch):
    monkeypatch.setattr("app.core.errors.secret_values", lambda: ["super-secret-key"])
    message = public_error(RuntimeError("failed super-secret-key in provider"))
    assert "super-secret-key" not in message
    assert "***" in message
