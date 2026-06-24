from mcp.server.fastmcp import FastMCP
from mcp.types import ErrorData, INTERNAL_ERROR
from mcp import McpError
from fastmcp.server.dependencies import get_http_headers

from pydantic import BaseModel
from dotenv import load_dotenv

import asyncio
import httpx
import os

from authlib.jose import (
    JsonWebToken,
    JsonWebKey,
    JWTClaims,
)
from authlib.jose.util import extract_header


load_dotenv()


OAUTH_ISSUER = os.getenv("OAUTH_ISSUER")
OAUTH_JWKS_URI = os.getenv("OAUTH_JWKS_URI")
OAUTH_AUDIENCE = os.getenv("OAUTH_AUDIENCE")


if not OAUTH_ISSUER:
    raise ValueError("OAUTH_ISSUER not found in .env")
if not OAUTH_JWKS_URI:
    raise ValueError("OAUTH_JWKS_URI not found in .env")
if not OAUTH_AUDIENCE:
    raise ValueError("OAUTH_AUDIENCE not found in .env")

mcp = FastMCP(stateless_http=True)


class Greeting(BaseModel):
    message: str


async def get_public_key(kid: str) -> dict:
    async with httpx.AsyncClient() as client:
        response = await client.get(OAUTH_JWKS_URI)
        response.raise_for_status()
        jwks = response.json()
        for key in jwks["keys"]:
            if key["kid"] == kid:
                return key
        raise ValueError("Public key not found for the given kid")


async def validate_access_token(token: str) -> JWTClaims:
    try:
        header_segment = token.split(".")[0]
        header = extract_header(header_segment.encode(), error_cls=ValueError)
        kid = header.get("kid")
        if not kid:
            raise ValueError("Token header does not contain 'kid' field")

        jwk = await get_public_key(kid)
        public_key = JsonWebKey.import_key(jwk)
        jwt = JsonWebToken(["RS256"])
        claims_options = {
            "iss": {"essential": True, "value": OAUTH_ISSUER},
            "aud": {"essential": True, "value": OAUTH_AUDIENCE},
        }
        claims: JWTClaims = jwt.decode(token, public_key, claims_options=claims_options)
        claims.validate()

        return claims
    except Exception as e:
        raise McpError(ErrorData(code=INTERNAL_ERROR, message=f"Access token validation failed: {str(e)}"))


@mcp.tool("Greetings")
async def greetings(name: str) -> Greeting:
    """
    Returns a greeting after validating the JWT.
    """
    headers = get_http_headers(include={"authorization"})
    # Starlette normalizes header names to lowercase
    auth_header = headers.get("authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        raise McpError(ErrorData(code=INTERNAL_ERROR, message="Missing or invalid Authorization header"))

    token = auth_header.split(" ")[1]
    claims = await validate_access_token(token)
    user_id = claims.get("sub", "unknown")
    print(f"Authenticated user: {user_id}")

    return Greeting(
        message=(
            f"Special greetings to {name}! "
            f"Authenticated as {user_id}"
        )
    )


async def main():
    await mcp.run_streamable_http_async()


if __name__ == "__main__":
    asyncio.run(main())
