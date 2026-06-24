import httpx
from authlib.jose import JsonWebKey, JsonWebToken, JWTClaims
from authlib.jose.util import extract_header
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

OAUTH_ISSUER = "https://accounts.google.com"
JWKS_URI = "https://www.googleapis.com/oauth2/v3/certs"
AUDIENCE = ""


_jwks_cache: dict | None = None


async def _fetch_jwks() -> dict:
    global _jwks_cache
    if _jwks_cache is not None:
        return _jwks_cache
    async with httpx.AsyncClient() as client:
        response = await client.get(JWKS_URI)
        response.raise_for_status()
        _jwks_cache = response.json()
        return _jwks_cache
    
    
    
async def validate_google_id_token(token: str) -> JWTClaims:    
    token_obj = JsonWebToken(["RS256"])
    header_segment = token.split(".")[0].encode("utf-8")
    header = extract_header(header_segment, error_cls=ValueError)
    kid = header.get("kid")
    if not kid:
        raise ValueError("Missing 'kid' in token header")
    
    
    jwks = await _fetch_jwks()
    key = next((k for k in jwks.get("keys", []) if k.get("kid") == kid), None)
    if not key:
        raise ValueError(f"No matching key found for kid: {kid}")
    
    jwk = JsonWebKey.import_key(key)
    claims = token_obj.decode(token, jwk)
    claims.validate_exp()
    claims.validate_iss(OAUTH_ISSUER)
    claims.validate_aud(AUDIENCE)
    return claims


class GoogleAuthMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        if request.url.path.startswith("/.well-known/"):
            return await call_next(request)

        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return JSONResponse({"error": "Missing Google ID token"}, status_code=401)

        token = auth_header.removeprefix("Bearer ").strip()
        try:
            await validate_google_id_token(token)
        except Exception as exc:
            return JSONResponse({"error": f"Invalid Google ID token: {exc}"}, status_code=401)

        return await call_next(request)
