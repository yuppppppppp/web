from datetime import datetime, timezone

from fastapi import APIRouter, status, HTTPException, Response, Request
from sqlalchemy import select, func, delete
from sqlalchemy.exc import IntegrityError

from app.auth import CurrentUser
from app.schemas import ErrorResponse, UserRead, RegisterRequest, LoginRequest, PasswordChange
from app.login_service import authenticate
from app.db import SessionDep, violated_constraint
from app.models import User, AuthSession
from app.security import (
    hash_password,
    verify_password,
    new_session_token,
    token_digest,
    SESSION_TTL, SESSION_COOKIE, COOKIE_SECURE
)

router = APIRouter(prefix="/api/auth", tags=["Вход"])

UNAUTHORIZED = {401: {"model": ErrorResponse, "description": "Не выполнен вход"}}

@router.post(
    "/register",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
    responses={409: {"model": ErrorResponse, "description": "Email уже зарегистрирован"}},
    summary="Регистрация студента",
)
def register(payload: RegisterRequest, session: SessionDep):
    user = User(
        email=payload.email,
        full_name=payload.full_name,
        password_hash=hash_password(payload.password),
    )
    session.add(user)
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        if violated_constraint(exc) == "users_email_key":
            raise HTTPException(status.HTTP_409_CONFLICT, "Этот email уже зарегистрирован") from exc
        raise
    return user

@router.post(
    "/login",
    response_model=UserRead,
    status_code=status.HTTP_200_OK,
    responses={401: {"model": ErrorResponse, "description": "Неверный логин или пароль"},
               429: {"model": ErrorResponse, "description": "Пять неудач за 15 минут"}},
    summary="Вход",
)
def login(payload: LoginRequest, response: Response, session: SessionDep):
    user = authenticate(session, payload.email, payload.password)

    token = new_session_token()
    session.add(
        AuthSession(
            token_hash=token_digest(token),
            user=user,
            expires_at=datetime.now(timezone.utc) + SESSION_TTL,
        )
    )
    session.commit()

    response.set_cookie(
        SESSION_COOKIE,
        token,
        max_age=int(SESSION_TTL.total_seconds()),
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="lax"
    )

    return user

@router.post(
    "/logout",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=UNAUTHORIZED,
    summary="Выход"
)
def logout(request: Request, response: Response, user: CurrentUser, session: SessionDep):
    token = request.cookies.get(SESSION_COOKIE, "")
    session.execute(delete(AuthSession).where(AuthSession.token_hash == token_digest(token)))
    session.commit()
    response.delete_cookie(SESSION_COOKIE, httponly=True, secure=COOKIE_SECURE, samesite="lax")

@router.get("/me", response_model=UserRead, responses=UNAUTHORIZED, summary="Кто я")
def me(user: CurrentUser):
    return user


@router.post('/password', status_code=204, summary='Сменить пароль и завершить остальные сессии',
             responses={**UNAUTHORIZED, 400: {'model': ErrorResponse, 'description': 'Старый пароль неверен'},
                        422: {'model': ErrorResponse, 'description': 'Новый пароль короче 15 символов'}})
def change_password(payload: PasswordChange, request: Request, user: CurrentUser, session: SessionDep):
    locked = session.scalar(select(User).where(User.id == user.id).with_for_update()
                            .execution_options(populate_existing=True))
    if not verify_password(locked.password_hash, payload.old_password):
        raise HTTPException(400, 'Старый пароль неверен')
    locked.password_hash = hash_password(payload.new_password)
    current_hash = token_digest(request.cookies.get(SESSION_COOKIE, ''))
    session.execute(delete(AuthSession).where(AuthSession.user_id == user.id,
                                              AuthSession.token_hash != current_hash))
    session.commit()
