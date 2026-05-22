from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from jwt import InvalidTokenError

from app.core.config import settings
from app.db.models import User
from app.modules.auth.dependencies import get_current_user
from app.modules.auth.repository import user_repository
from app.modules.auth.schemas import AuthTokenResponse, CurrentUserResponse, LoginRequest, RegisterRequest
from app.modules.auth.security import (
    create_access_token,
    create_refresh_token,
    decode_refresh_token,
    hash_password,
    verify_password,
)

router = APIRouter()


def _set_refresh_cookie(response: Response, refresh_token: str) -> None:
    response.set_cookie(
        key=settings.jwt_refresh_cookie_name,
        value=refresh_token,
        httponly=True,
        secure=False,
        samesite="lax",
        max_age=settings.jwt_refresh_expire_days * 24 * 60 * 60,
        path="/",
    )


@router.post("/register", response_model=AuthTokenResponse)
async def register(request: RegisterRequest, response: Response) -> AuthTokenResponse:
    existing = await user_repository.get_by_email(request.email)
    if existing is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already exists")

    user = await user_repository.create(email=request.email, password_hash=hash_password(request.password))
    _set_refresh_cookie(response, create_refresh_token(user.id))
    return AuthTokenResponse(access_token=create_access_token(user.id))


@router.post("/login", response_model=AuthTokenResponse)
async def login(request: LoginRequest, response: Response) -> AuthTokenResponse:
    user = await user_repository.get_by_email(request.email)
    if user is None or not verify_password(request.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    _set_refresh_cookie(response, create_refresh_token(user.id))
    return AuthTokenResponse(access_token=create_access_token(user.id))


@router.post("/refresh", response_model=AuthTokenResponse)
async def refresh(request: Request, response: Response) -> AuthTokenResponse:
    refresh_token = request.cookies.get(settings.jwt_refresh_cookie_name)
    if not refresh_token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing refresh token")
    try:
        user_id = decode_refresh_token(refresh_token)
    except (InvalidTokenError, KeyError, ValueError) as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token") from exc

    user = await user_repository.get_by_id(user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")

    _set_refresh_cookie(response, create_refresh_token(user.id))
    return AuthTokenResponse(access_token=create_access_token(user.id))


@router.post("/logout")
async def logout(response: Response) -> dict[str, str]:
    response.delete_cookie(settings.jwt_refresh_cookie_name, path="/")
    return {"status": "ok"}


@router.get("/me", response_model=CurrentUserResponse)
async def me(current_user: User = Depends(get_current_user)) -> CurrentUserResponse:
    return CurrentUserResponse(id=current_user.id, email=current_user.email)
