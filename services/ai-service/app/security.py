"""Authentication (JWT), password hashing, RBAC and audit logging."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from passlib.context import CryptContext

from .config import settings
from .db import execute, query_one

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")

# Role hierarchy — higher value implies all capabilities of lower roles.
ROLE_LEVEL = {
    "viewer": 1,
    "analyst": 2,
    "city_operator": 3,
    "super_admin": 4,
}


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


def create_access_token(username: str, role: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.JWT_EXPIRE_MINUTES)
    payload = {"sub": username, "role": role, "exp": expire}
    return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)


async def get_current_user(token: str = Depends(oauth2_scheme)) -> dict:
    cred_exc = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
        username = payload.get("sub")
        if username is None:
            raise cred_exc
    except JWTError:
        raise cred_exc

    user = query_one(
        "SELECT username, email, role, is_active FROM users WHERE username = %s",
        (username,),
    )
    if not user or not user["is_active"]:
        raise cred_exc
    return user


def require_role(min_role: str):
    """Dependency factory enforcing a minimum role level."""
    required = ROLE_LEVEL[min_role]

    async def _checker(user: dict = Depends(get_current_user)) -> dict:
        if ROLE_LEVEL.get(user["role"], 0) < required:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Requires '{min_role}' role or higher",
            )
        return user

    return _checker


def write_audit(user: dict | None, action: str, resource: str,
                request: Request | None = None, details: dict | None = None) -> None:
    ip = None
    if request is not None and request.client:
        ip = request.client.host
    execute(
        """INSERT INTO audit_logs (username, role, action, resource, ip, details)
           VALUES (%s, %s, %s, %s, %s, %s::jsonb)""",
        (
            (user or {}).get("username"),
            (user or {}).get("role"),
            action,
            resource,
            ip,
            __import__("json").dumps(details or {}),
        ),
    )
