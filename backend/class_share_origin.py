"""Origin used in class share links: public site on servers, tunnel on teacher-pc.

On ``teacher-pc`` the class link only exists through the supervisor tunnel
(``COUNSELORBOT_PUBLIC_ORIGIN``). On servers (production, school-server) the
public origin is ``COUNSELORBOT_PUBLIC_ORIGIN`` or, when unset, the origin of
the page in the browser; never request headers. No "tunnel inactive" warning.
"""
import os

from .install_profile import teacher_pc


def configured_public_origin() -> str:
    return os.environ.get("COUNSELORBOT_PUBLIC_ORIGIN", "").strip().rstrip("/")


def class_share_origin(request) -> tuple[str, bool]:
    """Return ``(origin, tunnel_required)``; an empty origin means no usable link."""
    public = configured_public_origin()
    if public:
        return public, teacher_pc()
    if teacher_pc():
        return "", True
    # Server without a configured public origin: never build the link from
    # request headers (X-Forwarded-Host is client-controlled, review #1072 NB-1).
    # The frontend falls back to the origin of the page the teacher is on.
    return "", False
