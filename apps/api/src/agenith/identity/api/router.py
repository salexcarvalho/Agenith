import secrets
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, EmailStr
from sqlalchemy.orm import Session as DbSession

from agenith.config import Settings
from agenith.identity.api.dependencies import (
    client_descriptor_from_request,
    get_audit_writer,
    get_current_session,
    get_db,
    get_login_rate_limiter,
    get_password_reset_token_repository,
    get_preference_repository,
    get_registration_rate_limiter,
    get_reset_request_rate_limiter,
    get_session_repository,
    get_settings_dep,
    get_user_repository,
    get_verification_token_repository,
    verify_csrf,
)
from agenith.identity.application.get_preferences import GetPreferencesUseCase
from agenith.identity.application.login import LoginUseCase
from agenith.identity.application.logout import LogoutUseCase
from agenith.identity.application.password_reset import PasswordResetUseCase
from agenith.identity.application.register import RegisterUseCase
from agenith.identity.application.sessions import SessionsUseCase
from agenith.identity.application.update_preferences import UpdatePreferencesUseCase
from agenith.identity.application.verify_email import VerifyEmailUseCase
from agenith.identity.domain.errors import (
    AccountNotVerified,
    InvalidCredentials,
    InvalidPassword,
    SessionNotFound,
    TokenInvalid,
)
from agenith.identity.infrastructure.audit import AuditWriter
from agenith.identity.infrastructure.rate_limiter import RateLimiter
from agenith.identity.infrastructure.repository import (
    EmailVerificationTokenRepository,
    PasswordResetTokenRepository,
    SessionRepository,
    UserPreferenceRepository,
    UserRepository,
)

router = APIRouter(prefix="/auth", tags=["identity"])


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str


class VerifyEmailRequest(BaseModel):
    token: str


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class PasswordResetRequestBody(BaseModel):
    email: EmailStr


class PasswordResetConfirmBody(BaseModel):
    token: str
    new_password: str


class PreferencesResponse(BaseModel):
    locale: str
    theme: str


class PreferencesRequest(BaseModel):
    locale: Literal["en-US", "pt-BR"] | None = None
    theme: Literal["light", "dark", "system"] | None = None


def _generic_error(code: str) -> HTTPException:
    return HTTPException(status_code=400, detail={"error": {"code": code}})


@router.post("/register", status_code=201)
def register(
    body: RegisterRequest,
    request: Request,
    users: UserRepository = Depends(get_user_repository),
    verification_tokens: EmailVerificationTokenRepository = Depends(
        get_verification_token_repository
    ),
    db: DbSession = Depends(get_db),
    settings: Settings = Depends(get_settings_dep),
    audit: AuditWriter = Depends(get_audit_writer),
    rate_limiter: RateLimiter = Depends(get_registration_rate_limiter),
) -> dict:
    client_ip = request.client.host if request.client else "unknown"
    allowed, retry_after = rate_limiter.check_and_increment(client_ip)
    if not allowed:
        raise HTTPException(
            status_code=429,
            detail={"error": {"code": "rate_limited"}},
            headers={"Retry-After": str(retry_after)},
        )

    use_case = RegisterUseCase(users, verification_tokens, db, settings, audit)
    try:
        result = use_case.execute(body.email, body.password)
    except InvalidPassword as exc:
        raise HTTPException(
            status_code=422,
            detail={"error": {"code": "password_policy_violation", "rules": exc.violated_rules}},
        ) from exc

    return {"status": result.status, "verification_required": result.verification_required}


@router.post("/verify-email")
def verify_email(
    body: VerifyEmailRequest,
    users: UserRepository = Depends(get_user_repository),
    verification_tokens: EmailVerificationTokenRepository = Depends(
        get_verification_token_repository
    ),
) -> dict:
    use_case = VerifyEmailUseCase(users, verification_tokens)
    try:
        use_case.execute(body.token)
    except TokenInvalid as exc:
        raise _generic_error("token_invalid") from exc
    return {"status": "verified"}


@router.post("/login")
def login(
    body: LoginRequest,
    request: Request,
    response: Response,
    settings: Settings = Depends(get_settings_dep),
    users: UserRepository = Depends(get_user_repository),
    sessions: SessionRepository = Depends(get_session_repository),
    audit: AuditWriter = Depends(get_audit_writer),
    rate_limiter: RateLimiter = Depends(get_login_rate_limiter),
) -> dict:
    allowed, retry_after = rate_limiter.check_and_increment(body.email.lower())
    if not allowed:
        audit.record("rate_limit_blocked", None, {"email_domain": body.email.split("@")[-1]})
        raise HTTPException(
            status_code=429,
            detail={"error": {"code": "rate_limited"}},
            headers={"Retry-After": str(retry_after)},
        )

    use_case = LoginUseCase(users, sessions, audit)
    client_descriptor = client_descriptor_from_request(request)
    try:
        result = use_case.execute(body.email, body.password, client_descriptor)
    except InvalidCredentials as exc:
        raise HTTPException(
            status_code=401, detail={"error": {"code": "invalid_credentials"}}
        ) from exc
    except AccountNotVerified as exc:
        raise HTTPException(
            status_code=403, detail={"error": {"code": "email_not_verified"}}
        ) from exc

    csrf_token = secrets.token_urlsafe(32)
    response.set_cookie(
        key=settings.SESSION_COOKIE_NAME,
        value=str(result.session_id),
        httponly=True,
        secure=settings.SESSION_COOKIE_SECURE,
        samesite="lax",
    )
    response.set_cookie(
        key="agenith_csrf",
        value=csrf_token,
        httponly=False,  # must be readable by JS to echo back in X-CSRF-Token
        secure=settings.SESSION_COOKIE_SECURE,
        samesite="lax",
    )
    return {"status": "ok", "session_token": str(result.session_id), "csrf_token": csrf_token}


@router.post("/logout", dependencies=[Depends(verify_csrf)])
def logout(
    response: Response,
    session=Depends(get_current_session),
    sessions: SessionRepository = Depends(get_session_repository),
    audit: AuditWriter = Depends(get_audit_writer),
    settings: Settings = Depends(get_settings_dep),
) -> dict:
    use_case = LogoutUseCase(sessions, audit)
    use_case.execute_single(session.id, session.user_id)
    response.delete_cookie(settings.SESSION_COOKIE_NAME)
    response.delete_cookie("agenith_csrf")
    return {"status": "ok"}


@router.post("/logout-all", dependencies=[Depends(verify_csrf)])
def logout_all(
    response: Response,
    session=Depends(get_current_session),
    sessions: SessionRepository = Depends(get_session_repository),
    audit: AuditWriter = Depends(get_audit_writer),
    settings: Settings = Depends(get_settings_dep),
) -> dict:
    use_case = LogoutUseCase(sessions, audit)
    use_case.execute_all(session.user_id)
    response.delete_cookie(settings.SESSION_COOKIE_NAME)
    response.delete_cookie("agenith_csrf")
    return {"status": "ok"}


@router.post("/password-reset/request")
def password_reset_request(
    body: PasswordResetRequestBody,
    users: UserRepository = Depends(get_user_repository),
    reset_tokens: PasswordResetTokenRepository = Depends(get_password_reset_token_repository),
    db: DbSession = Depends(get_db),
    settings: Settings = Depends(get_settings_dep),
    audit: AuditWriter = Depends(get_audit_writer),
    rate_limiter: RateLimiter = Depends(get_reset_request_rate_limiter),
) -> dict:
    allowed, retry_after = rate_limiter.check_and_increment(body.email.lower())
    if not allowed:
        raise HTTPException(
            status_code=429,
            detail={"error": {"code": "rate_limited"}},
            headers={"Retry-After": str(retry_after)},
        )

    use_case = PasswordResetUseCase(
        users, reset_tokens, sessions=None, db=db, settings=settings, audit=audit
    )
    use_case.request_reset(body.email)
    return {"status": "ok"}


@router.post("/password-reset/confirm")
def password_reset_confirm(
    body: PasswordResetConfirmBody,
    users: UserRepository = Depends(get_user_repository),
    reset_tokens: PasswordResetTokenRepository = Depends(get_password_reset_token_repository),
    sessions: SessionRepository = Depends(get_session_repository),
    audit: AuditWriter = Depends(get_audit_writer),
) -> dict:
    use_case = PasswordResetUseCase(
        users, reset_tokens, sessions=sessions, db=None, settings=None, audit=audit
    )
    try:
        use_case.confirm_reset(body.token, body.new_password)
    except TokenInvalid as exc:
        raise _generic_error("token_invalid") from exc
    except InvalidPassword as exc:
        raise HTTPException(
            status_code=422,
            detail={"error": {"code": "password_policy_violation", "rules": exc.violated_rules}},
        ) from exc
    return {"status": "ok"}


@router.get("/sessions")
def list_sessions(
    session=Depends(get_current_session),
    sessions: SessionRepository = Depends(get_session_repository),
) -> dict:
    use_case = SessionsUseCase(sessions)
    result = use_case.list_for_user(session.user_id, current_session_id=session.id)
    return {
        "sessions": [
            {
                "id": str(item.id),
                "created_at": item.created_at.isoformat(),
                "last_used_at": item.last_used_at.isoformat(),
                "client_descriptor": item.client_descriptor,
                "is_current": item.id == session.id,
            }
            for item in result
        ]
    }


@router.delete("/sessions/{target_session_id}", dependencies=[Depends(verify_csrf)])
def revoke_session(
    target_session_id: str,
    session=Depends(get_current_session),
    sessions: SessionRepository = Depends(get_session_repository),
    audit: AuditWriter = Depends(get_audit_writer),
) -> dict:
    use_case = SessionsUseCase(sessions, audit)
    try:
        use_case.revoke(target_session_id, requesting_user_id=session.user_id)
    except SessionNotFound as exc:
        raise HTTPException(
            status_code=404, detail={"error": {"code": "session_not_found"}}
        ) from exc
    return {"status": "ok"}


# Users endpoints (not under /auth prefix)
users_router = APIRouter(prefix="/users", tags=["identity"])


@users_router.get("/me/preferences")
def get_preferences(
    session=Depends(get_current_session),
    preferences: UserPreferenceRepository = Depends(get_preference_repository),
) -> PreferencesResponse:
    use_case = GetPreferencesUseCase(preferences)
    prefs = use_case.execute(session.user_id)
    return PreferencesResponse(locale=prefs.locale, theme=prefs.theme)


@users_router.put("/me/preferences")
def update_preferences(
    body: PreferencesRequest,
    session=Depends(get_current_session),
    preferences: UserPreferenceRepository = Depends(get_preference_repository),
) -> PreferencesResponse:
    use_case = UpdatePreferencesUseCase(preferences)
    prefs = use_case.execute(session.user_id, locale=body.locale, theme=body.theme)
    return PreferencesResponse(locale=prefs.locale, theme=prefs.theme)


