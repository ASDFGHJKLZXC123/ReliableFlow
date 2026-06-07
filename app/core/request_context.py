import contextvars
import secrets


_request_id: contextvars.ContextVar[str | None] = contextvars.ContextVar("request_id", default=None)

_ID_BYTES = 8


def get_request_id() -> str | None:
    """Return the request id bound to the current context, or None."""
    return _request_id.get()


def set_request_id(value: str) -> contextvars.Token:
    """Bind value as the current request id and return a reset token."""
    return _request_id.set(value)


def reset_request_id(token: contextvars.Token) -> None:
    """Restore the request id to the value captured by token."""
    _request_id.reset(token)


def new_request_id() -> str:
    """Return a short, URL-safe request id prefixed with req_."""
    return f"req_{secrets.token_hex(_ID_BYTES)}"
