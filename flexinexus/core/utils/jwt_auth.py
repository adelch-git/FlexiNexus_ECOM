from __future__ import annotations

import time
from typing import Optional, Dict, Any
import time as _time
import httpx


def verify_jwt(token: str, jwks_url: Optional[str], issuer: Optional[str], audience: Optional[str]) -> Dict[str, Any] | None:
    """Verify JWT using PyJWT and optional JWKS URL.

    Returns claims dict on success, else None. Soft-fail if PyJWT missing.
    """
    try:
        import jwt  # PyJWT
        from jwt import PyJWKClient
    except Exception:
        return None
    try:
        if not token:
            return None
        token = token.replace("Bearer ", "").strip()
        options = {"verify_aud": bool(audience)}
        if jwks_url:
            jwks_client = PyJWKClient(jwks_url)
            signing_key = jwks_client.get_signing_key_from_jwt(token)
            claims = jwt.decode(token, signing_key.key, algorithms=["RS256", "RS512"], audience=audience, issuer=issuer, options=options)
        else:
            # Allow HS256 path if env provides a shared secret in audience (not ideal, placeholder)
            return None
        # Basic checks
        if claims.get("exp") and int(claims["exp"]) < int(time.time()):
            return None
        return claims
    except Exception:
        return None


_JWKS_CACHE: dict[str, dict[str, Any]] = {}


def jwks_health(jwks_url: Optional[str], ttl_seconds: int = 300) -> bool:
    if not jwks_url:
        return False
    now = int(_time.time())
    cached = _JWKS_CACHE.get(jwks_url)
    if cached and (now - cached.get('ts', 0) < ttl_seconds):
        return bool(cached.get('ok'))
    try:
        with httpx.Client(timeout=3.0) as client:
            resp = client.get(jwks_url)
            ok = (resp.status_code == 200) and bool((resp.json() or {}).get('keys'))
    except Exception:
        ok = False
    _JWKS_CACHE[jwks_url] = {'ok': ok, 'ts': now}
    return ok
