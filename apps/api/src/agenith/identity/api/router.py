import secrets
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, EmailStr
from sqlalchemy.orm import Session as DbSession

from agenith.config import Settings
from agenith.identity.api.dependencies import (
    client_descriptor_from_request,
    get_audit_writer,
    get_change_password_rate_limiter,
    get_current_session,
    get_db,
    get_login_rate_limiter,
    get_password_reset_token_repository,
    get_preference_repository,
    get_profile_repository,
    get_reactivation_rate_limiter,
    get_registration_rate_limiter,
    get_reset_request_rate_limiter,
    get_session_repository,
    get_settings_dep,
    get_user_repository,
    get_verification_token_repository,
    verify_csrf,
)
from agenith.identity.application.change_password import ChangePasswordUseCase
from agenith.identity.application.deactivate_account import deactivate_account
from agenith.identity.application.delete_account import delete_account
from agenith.identity.application.get_preferences import GetPreferencesUseCase
from agenith.identity.application.get_profile import GetProfileUseCase
from agenith.identity.application.login import LoginUseCase
from agenith.identity.application.logout import LogoutUseCase
from agenith.identity.application.password_reset import PasswordResetUseCase
from agenith.identity.application.reactivate_account import reactivate_account
from agenith.identity.application.register import RegisterUseCase
from agenith.identity.application.remove_avatar import remove_avatar
from agenith.identity.application.sessions import SessionsUseCase
from agenith.identity.application.update_preferences import UpdatePreferencesUseCase
from agenith.identity.application.update_profile import UpdateProfileUseCase
from agenith.identity.application.upload_avatar import (
    AvatarTooLarge,
    DisallowedAvatarContentType,
    confirm_avatar_upload,
    request_avatar_upload,
)
from agenith.identity.application.verify_email import VerifyEmailUseCase
from agenith.identity.domain.errors import (
    AccountDeactivated,
    AccountNotVerified,
    ConfirmationMismatch,
    InvalidCredentials,
    InvalidCurrentPassword,
    InvalidDisplayName,
    InvalidPassword,
    LastActiveOwnerError,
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
    UserProfileRepository,
    UserRepository,
)
from agenith.storage.dependencies import get_storage_port
from agenith.storage.port import StoragePort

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


class GoogleCallbackRequest(BaseModel):
    state: str
    code: str


def _social_unavailable() -> HTTPException:
    return HTTPException(status_code=503, detail={"error": {"code": "social_login_unavailable"}})


@router.post("/google/start")
def google_login_start(
    settings: Settings = Depends(get_settings_dep),
    db=Depends(get_db),
) -> dict:
    """Feature 036 — issues single-use state + PKCE and returns Google's authorize URL."""
    from agenith.identity.application.social_login import (
        SocialLoginUnavailable,
        start_google_login,
    )
    from agenith.identity.infrastructure.google_oidc import GoogleOidcClient

    try:
        url = start_google_login(db, settings, GoogleOidcClient())
    except SocialLoginUnavailable:
        raise _social_unavailable() from None
    return {"authorization_url": url}


@router.post("/google/callback")
def google_login_callback(
    body: GoogleCallbackRequest,
    request: Request,
    response: Response,
    settings: Settings = Depends(get_settings_dep),
    db=Depends(get_db),
    audit: AuditWriter = Depends(get_audit_writer),
) -> dict:
    """Feature 036 — consumes the state, exchanges the code and opens a session with the
    same cookie/CSRF contract as password login."""
    from agenith.identity.application.social_login import (
        InvalidOidcState,
        SocialLoginUnavailable,
        complete_google_login,
    )
    from agenith.identity.domain.oidc import OidcProviderError
    from agenith.identity.infrastructure.google_oidc import GoogleOidcClient

    try:
        result = complete_google_login(
            db, settings, GoogleOidcClient(), audit,
            body.state, body.code, client_descriptor_from_request(request),
        )
    except SocialLoginUnavailable:
        raise _social_unavailable() from None
    except InvalidOidcState:
        raise HTTPException(status_code=400, detail={"error": {"code": "invalid_state"}}) from None
    except OidcProviderError:
        raise HTTPException(status_code=502, detail={"error": {"code": "provider_error"}}) from None
    except AccountNotVerified:
        raise HTTPException(status_code=403, detail={"error": {"code": "email_not_verified"}}) from None
    except AccountDeactivated:
        raise HTTPException(status_code=401, detail={"error": {"code": "account_deactivated"}}) from None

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
    return {
        "status": "ok",
        "outcome": result.outcome,
        "session_token": str(result.session_id),
        "csrf_token": csrf_token,
    }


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
    # Only *failed* attempts count toward the window (plan.md: "429 after 5 failed attempts").
    # Counting successful logins too would lock out a user who simply signs in on a few
    # devices, or re-authenticates after a logout, within the same 15 minutes.
    limiter_key = body.email.lower()
    allowed, retry_after = rate_limiter.check(limiter_key)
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
        rate_limiter.register_failure(limiter_key)
        raise HTTPException(
            status_code=401, detail={"error": {"code": "invalid_credentials"}}
        ) from exc
    except AccountNotVerified as exc:
        raise HTTPException(
            status_code=403, detail={"error": {"code": "email_not_verified"}}
        ) from exc
    except AccountDeactivated as exc:
        raise HTTPException(
            status_code=401, detail={"error": {"code": "account_deactivated"}}
        ) from exc

    rate_limiter.reset(limiter_key)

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


class ReactivateAccountRequest(BaseModel):
    email: EmailStr


class DeleteAccountRequest(BaseModel):
    confirmation: str


def _last_active_owner_conflict(exc: LastActiveOwnerError) -> HTTPException:
    return HTTPException(
        status_code=409,
        detail={
            "error": {
                "code": "last_active_owner",
                "organization_ids": [str(org_id) for org_id in exc.organization_ids],
            }
        },
    )


@router.post("/account/deactivate", dependencies=[Depends(verify_csrf)])
def deactivate_own_account(
    response: Response,
    session=Depends(get_current_session),
    db: DbSession = Depends(get_db),
    users: UserRepository = Depends(get_user_repository),
    sessions: SessionRepository = Depends(get_session_repository),
    audit: AuditWriter = Depends(get_audit_writer),
    settings: Settings = Depends(get_settings_dep),
) -> Response:
    try:
        deactivate_account(db, users, sessions, audit, session.user_id, session.user_id)
    except LastActiveOwnerError as exc:
        raise _last_active_owner_conflict(exc) from exc
    response.delete_cookie(settings.SESSION_COOKIE_NAME)
    response.delete_cookie("agenith_csrf")
    response.status_code = 204
    return response


@router.post("/account/reactivate")
def reactivate_own_account(
    body: ReactivateAccountRequest,
    users: UserRepository = Depends(get_user_repository),
    audit: AuditWriter = Depends(get_audit_writer),
    rate_limiter: RateLimiter = Depends(get_reactivation_rate_limiter),
) -> Response:
    allowed, retry_after = rate_limiter.check_and_increment(body.email.lower())
    if not allowed:
        raise HTTPException(
            status_code=429,
            detail={"error": {"code": "rate_limited"}},
            headers={"Retry-After": str(retry_after)},
        )

    # Non-enumerating (mirrors password-reset/request): identical 204 regardless of whether
    # the email exists, is not inactive, or was administratively (not self-) deactivated.
    user = users.get_by_email(body.email)
    if user is not None:
        reactivate_account(users, audit, user, is_administrative=False, actor_id=None)
    return Response(status_code=204)


@router.post("/account/delete", dependencies=[Depends(verify_csrf)])
def delete_own_account(
    body: DeleteAccountRequest,
    response: Response,
    session=Depends(get_current_session),
    db: DbSession = Depends(get_db),
    users: UserRepository = Depends(get_user_repository),
    sessions: SessionRepository = Depends(get_session_repository),
    profiles: UserProfileRepository = Depends(get_profile_repository),
    audit: AuditWriter = Depends(get_audit_writer),
    settings: Settings = Depends(get_settings_dep),
) -> Response:
    try:
        delete_account(db, users, sessions, profiles, audit, session.user_id, body.confirmation)
    except ConfirmationMismatch as exc:
        raise HTTPException(
            status_code=422, detail={"error": {"code": "confirmation_mismatch"}}
        ) from exc
    except LastActiveOwnerError as exc:
        raise _last_active_owner_conflict(exc) from exc
    response.delete_cookie(settings.SESSION_COOKIE_NAME)
    response.delete_cookie("agenith_csrf")
    response.status_code = 204
    return response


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


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str


@router.post("/change-password", dependencies=[Depends(verify_csrf)])
def change_password(
    body: ChangePasswordRequest,
    session=Depends(get_current_session),
    users: UserRepository = Depends(get_user_repository),
    audit: AuditWriter = Depends(get_audit_writer),
    rate_limiter: RateLimiter = Depends(get_change_password_rate_limiter),
) -> dict:
    """In-session password change (feature 023) — independent of the forgot-password-by-email
    flow above; requires the current password, not a token."""
    allowed, retry_after = rate_limiter.check_and_increment(str(session.user_id))
    if not allowed:
        raise HTTPException(
            status_code=429,
            detail={"error": {"code": "rate_limited"}},
            headers={"Retry-After": str(retry_after)},
        )

    use_case = ChangePasswordUseCase(users, audit)
    try:
        use_case.execute(session.user_id, body.current_password, body.new_password)
    except InvalidCurrentPassword as exc:
        raise HTTPException(
            status_code=401, detail={"error": {"code": "invalid_current_password"}}
        ) from exc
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


# ---------------------------------------------------------------------------
# Account profile (feature 023)
# ---------------------------------------------------------------------------


class ProfileResponse(BaseModel):
    id: str
    email: str
    display_name: str | None
    avatar_url: str | None


def _profile_response(user, profile, storage: StoragePort) -> ProfileResponse:
    avatar_url = storage.presigned_download_url(profile.avatar_object_key) if profile.avatar_object_key else None
    return ProfileResponse(
        id=str(user.id), email=user.email, display_name=profile.display_name, avatar_url=avatar_url
    )


@users_router.get("/me")
def get_profile(
    session=Depends(get_current_session),
    users: UserRepository = Depends(get_user_repository),
    profiles: UserProfileRepository = Depends(get_profile_repository),
    storage: StoragePort = Depends(get_storage_port),
) -> ProfileResponse:
    user = users.get_by_id(session.user_id)
    profile = GetProfileUseCase(profiles).execute(session.user_id)
    return _profile_response(user, profile, storage)


class UpdateProfileRequest(BaseModel):
    display_name: str | None = None


@users_router.put("/me")
def update_profile(
    body: UpdateProfileRequest,
    session=Depends(get_current_session),
    users: UserRepository = Depends(get_user_repository),
    profiles: UserProfileRepository = Depends(get_profile_repository),
    storage: StoragePort = Depends(get_storage_port),
) -> ProfileResponse:
    user = users.get_by_id(session.user_id)
    try:
        profile = UpdateProfileUseCase(profiles).execute(session.user_id, body.display_name)
    except InvalidDisplayName as exc:
        raise HTTPException(
            status_code=422, detail={"error": {"code": "invalid_display_name"}}
        ) from exc
    return _profile_response(user, profile, storage)


class AvatarUploadRequest(BaseModel):
    content_type: str
    size_bytes: int


class AvatarUploadResponse(BaseModel):
    upload_url: str
    avatar_object_key: str


@users_router.post("/me/avatar/upload-url", status_code=201)
def request_avatar_upload_url(
    body: AvatarUploadRequest,
    session=Depends(get_current_session),
    settings: Settings = Depends(get_settings_dep),
    storage: StoragePort = Depends(get_storage_port),
) -> AvatarUploadResponse:
    try:
        avatar_object_key, upload_url = request_avatar_upload(
            storage, settings.AGENITH_ENV, session.user_id, body.content_type, body.size_bytes
        )
    except DisallowedAvatarContentType as exc:
        raise HTTPException(
            status_code=422, detail={"error": {"code": "content_type_not_allowed"}}
        ) from exc
    except AvatarTooLarge as exc:
        raise HTTPException(status_code=422, detail={"error": {"code": "file_too_large"}}) from exc
    return AvatarUploadResponse(upload_url=upload_url, avatar_object_key=avatar_object_key)


class ConfirmAvatarRequest(BaseModel):
    avatar_object_key: str
    content_type: str


@users_router.post("/me/avatar/confirm")
def confirm_avatar(
    body: ConfirmAvatarRequest,
    session=Depends(get_current_session),
    users: UserRepository = Depends(get_user_repository),
    profiles: UserProfileRepository = Depends(get_profile_repository),
    storage: StoragePort = Depends(get_storage_port),
) -> ProfileResponse:
    user = users.get_by_id(session.user_id)
    profile = confirm_avatar_upload(
        profiles, storage, session.user_id, body.avatar_object_key, body.content_type
    )
    return _profile_response(user, profile, storage)


@users_router.delete("/me/avatar", status_code=204)
def delete_avatar(
    session=Depends(get_current_session),
    profiles: UserProfileRepository = Depends(get_profile_repository),
    storage: StoragePort = Depends(get_storage_port),
) -> None:
    remove_avatar(profiles, storage, session.user_id)


