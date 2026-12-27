"""
Who is asking? The browser can't be trusted to say.

After the Auth0 login we give the browser a session token that we signed. Every
request sends it back, and we read the user and roles from it. If someone edits
the token, the signature no longer matches and the request is refused.
"""
import time

import jwt
from fastapi import Header, HTTPException
from pydantic import BaseModel

from app.config import settings

SESSION_SECONDS = 8 * 60 * 60


class User(BaseModel):
    auth0_sub: str
    email: str | None = None
    roles: list[str] = []

    @property
    def principals(self) -> list[str]:
        """What this user may read. A manager can read staff documents too."""
        roles = set(self.roles)
        if "manager" in roles:
            roles.add("staff")
        return ["public"] + [f"role:{r}" for r in sorted(roles)]


def create_session_token(user: User) -> str:
    claims = {**user.model_dump(), "exp": int(time.time()) + SESSION_SECONDS}
    return jwt.encode(claims, settings.SESSION_SECRET, algorithm="HS256")


def current_user(authorization: str = Header("")) -> User:
    try:
        claims = jwt.decode(authorization.removeprefix("Bearer "), settings.SESSION_SECRET, algorithms=["HS256"])
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Please log in again.")
    return User(**claims)


def staff_or_manager(authorization: str = Header("")) -> User:
    user = current_user(authorization)
    if not {"staff", "manager"} & set(user.roles):
        raise HTTPException(status_code=403, detail="Only staff and managers can do this.")
    return user


def manager_only(authorization: str = Header("")) -> User:
    user = current_user(authorization)
    if "manager" not in user.roles:
        raise HTTPException(status_code=403, detail="Only managers can do this.")
    return user
