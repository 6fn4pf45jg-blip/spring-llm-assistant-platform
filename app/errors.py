from .config import secret_values


def public_error(exc: Exception) -> str:
    text = str(exc)
    for secret in secret_values():
        text = text.replace(secret, "***")
    return text
