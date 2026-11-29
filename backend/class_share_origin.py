"""Origin used in class share links: public site on servers, tunnel on teacher-pc.

On ``teacher-pc`` the class link only exists through the supervisor tunnel
(``COUNSELORBOT_PUBLIC_ORIGIN``). On servers (production, school-server) the
public origin defaults to the request origin, so no "tunnel inactive" warning.
"""
import os

from .install_profile import teacher_pc


def configured_public_origin() -> str:
    return os.environ.get("COUNSELORBOT_PUBLIC_ORIGIN", "").strip().rstrip("/")


def request_origin(request) -> str:
    proto = (request.headers.get("x-forwarded-proto", "").split(",")[0].strip()
             or request.url.scheme)
    host = (request.headers.get("x-forwarded-host", "").split(",")[0].strip()
            or request.headers.get("host", "") or request.url.netloc)
    return f"{proto}://{host}".rstrip("/") if host else ""


def class_share_origin(request) -> tuple[str, bool]:
    """Return ``(origin, tunnel_required)``; an empty origin means no usable link."""
    public = configured_public_origin()
    if public:
        return public, teacher_pc()
    if teacher_pc():
        return "", True
    return request_origin(request), False
