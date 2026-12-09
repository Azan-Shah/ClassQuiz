# SPDX-License-Identifier: MPL-2.0

"""Purpose-scoped credentials for server requests and the classroom browser handoff."""

import hashlib
import time
from urllib.parse import urlsplit

from fastapi import HTTPException, Request
from jose import JWTError, jwt

from classquiz.config import settings

ID_PATTERN = r"^[0-9a-f]{32}$"
ENTRY_AUDIENCE = "classquiz:entry:v1"
CREATE_AUDIENCE = "classquiz:create:v1"
REVOKE_AUDIENCE = "classquiz:revoke:v1"
COOKIE_AUDIENCE = "classquiz:classroom-cookie:v1"
RESULT_AUDIENCE = "hsehub:result:v1"


def hse_origin():
    value = settings().hse_classroom_origin.rstrip("/")
    try:
        url = urlsplit(value)
        if (
            url.hostname
            and not url.username
            and not url.password
            and not (url.path or url.query or url.fragment)
            and (url.scheme == "https" or url.scheme == "http" and url.hostname in {"localhost", "127.0.0.1"})
        ):
            return value
    except ValueError:
        pass
    return ""


def quiz_origin():
    return settings().root_address.rstrip("/")


def secret():
    return settings().hse_classroom_shared_secret


def enabled():
    return bool(hse_origin() and len(secret()) >= 32)


def digest(body):
    return hashlib.sha256(body).hexdigest()


def encode(audience, lifetime, **claims):
    issued = int(time.time())
    return jwt.encode(
        {**claims, "aud": audience, "iss": quiz_origin(), "iat": issued, "exp": issued + lifetime},
        secret(),
        algorithm="HS256",
    )


def verify(value, audience, *, local=False):
    if not enabled():
        raise HTTPException(404, "The HSE Hub integration is unavailable.")
    issuer = quiz_origin() if local else hse_origin()
    try:
        return jwt.decode(
            value,
            secret(),
            algorithms=["HS256"],
            audience=audience,
            issuer=issuer,
            options={"require_exp": True, "require_iat": True, "require_aud": True, "require_iss": True},
        )
    except JWTError:
        raise HTTPException(401, "Open the assessment from HSE Hub to continue.") from None


async def bounded_body(request: Request, limit):
    chunks = bytearray()
    async for chunk in request.stream():
        if len(chunks) + len(chunk) > limit:
            raise HTTPException(413, "This classroom request is too large.")
        chunks.extend(chunk)
    return bytes(chunks)
