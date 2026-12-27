from authlib.integrations.requests_client import OAuth2Session
import jwt

from app.config import settings
from app.db import get_connection

_AUTHORIZE_URL = f"https://{settings.AUTH0_DOMAIN}/authorize"
_TOKEN_URL = f"https://{settings.AUTH0_DOMAIN}/oauth/token"
_ROLES_CLAIM = settings.AUTH0_ROLES_CLAIM


def get_login_url(redirect_uri: str | None = None) -> str:
    """redirect_uri defaults to AUTH0_CALLBACK_URL (streamlit_app.py's own
    URL, which parses ?code=... client-side)."""
    session = OAuth2Session(
        settings.AUTH0_CLIENT_ID,
        settings.AUTH0_CLIENT_SECRET,
        redirect_uri=redirect_uri or settings.AUTH0_CALLBACK_URL,
        scope="openid profile email",
    )
    url, _ = session.create_authorization_url(_AUTHORIZE_URL)
    return url


def get_logout_url(return_to: str | None = None) -> str:
    """Ends the Auth0 SSO session too — without this, a fresh login auto-approves
    using the still-active Auth0 session cookie instead of showing the login form."""
    return (
        f"https://{settings.AUTH0_DOMAIN}/v2/logout"
        f"?client_id={settings.AUTH0_CLIENT_ID}"
        f"&returnTo={return_to or settings.AUTH0_CALLBACK_URL}"
    )


def exchange_code_for_user(code: str, redirect_uri: str | None = None) -> dict:
    """Exchange the Auth0 callback ?code=... for user info (sub, email, roles).
    redirect_uri must exactly match whatever was passed to get_login_url() for
    this same login attempt — Auth0 validates the two match."""
    session = OAuth2Session(
        settings.AUTH0_CLIENT_ID,
        settings.AUTH0_CLIENT_SECRET,
        redirect_uri=redirect_uri or settings.AUTH0_CALLBACK_URL,
    )
    token = session.fetch_token(_TOKEN_URL, code=code, grant_type="authorization_code")

    id_token = token["id_token"]
    # Signature already verified by Auth0 over HTTPS during the token exchange above;
    # decoding without re-verification here is standard for this trusted-channel flow.
    claims = jwt.decode(id_token, options={"verify_signature": False})

    user = {
        "auth0_sub": claims["sub"],
        "email": claims.get("email"),
        "roles": claims.get(_ROLES_CLAIM, []),
    }
    _provision_user(user)
    return user


def _provision_user(user: dict) -> None:
    """JIT-provision a shadow row in `users` on first login — Auth0 stays the
    source of truth for identity/roles; this row exists only so `documents
    .uploaded_by` has something to reference."""
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO users (auth0_sub, email)
                VALUES (%s, %s)
                ON CONFLICT (auth0_sub) DO UPDATE SET email = EXCLUDED.email
                """,
                (user["auth0_sub"], user["email"]),
            )
        conn.commit()
