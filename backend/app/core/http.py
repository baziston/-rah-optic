"""Small helpers for request metadata used in sessions and audit logs."""

from fastapi import Request

MAX_IP_LENGTH = 60
MAX_USER_AGENT_LENGTH = 300


def client_ip(request: Request | None) -> str | None:
    """Best-effort client IP.

    When the app sits behind a reverse proxy, run Uvicorn with
    `--proxy-headers` and a trusted `--forwarded-allow-ips` value so that
    `request.client` reflects the real client instead of the proxy.
    """
    if request is None:
        return None

    if request.client and request.client.host:
        return request.client.host[:MAX_IP_LENGTH]

    return None


def user_agent(request: Request | None) -> str | None:
    if request is None:
        return None

    value = request.headers.get("user-agent")

    if not value:
        return None

    return value[:MAX_USER_AGENT_LENGTH]
