from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordRequestForm

from ..db import query_one
from ..schemas import Token, UserOut
from ..security import (create_access_token, get_current_user, verify_password,
                        write_audit)

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=Token)
def login(request: Request, form: OAuth2PasswordRequestForm = Depends()):
    user = query_one(
        "SELECT username, hashed_password, role, is_active FROM users WHERE username = %s",
        (form.username,),
    )
    if not user or not verify_password(form.password, user["hashed_password"]):
        write_audit({"username": form.username}, "login_failed", "auth", request)
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Incorrect username or password")
    if not user["is_active"]:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "User disabled")

    token = create_access_token(user["username"], user["role"])
    write_audit(user, "login_success", "auth", request)
    return Token(access_token=token, role=user["role"], username=user["username"])


@router.get("/me", response_model=UserOut)
def me(user: dict = Depends(get_current_user)):
    return UserOut(**user)
