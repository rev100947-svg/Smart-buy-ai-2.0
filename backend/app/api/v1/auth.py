from datetime import datetime, timedelta, timezone
import secrets
from fastapi import APIRouter, Depends, HTTPException, Response, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.middleware.auth import get_current_user
from app.models.models import AuditLog, PasswordResetToken, User, UserProfile, Wishlist
from app.schemas.schemas import TokenResponse, UserLogin, UserProfileUpdate, UserRegister

router = APIRouter(tags=["Auth & Users"])


def _serialize_user(user: User) -> dict:
    profile = user.profile
    return {
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "role": user.role,
        "preferred_language": user.preferred_language,
        "profile": {
            "persona": profile.persona if profile else "budget_conscious",
            "preferred_cards": profile.preferred_cards if profile else [],
            "preferred_platforms": profile.preferred_platforms if profile else [],
            "score_weights": profile.score_weights if profile else {},
            "notification_prefs": profile.notification_prefs if profile else {},
            "telegram_chat_id": profile.telegram_chat_id if profile else None,
            "default_ai_mode": profile.default_ai_mode if profile else "quick",
            "voice_enabled": profile.voice_enabled if profile else True,
            "voice_speed": profile.voice_speed if profile else 1.0,
            "consent_camera": profile.consent_camera if profile else False,
            "consent_voice": profile.consent_voice if profile else False,
        },
    }


@router.post("/auth/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: UserRegister, response: Response, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == payload.email.lower()).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email is already registered")

    user = User(
        email=payload.email.lower(),
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
        role="user",
        preferred_language=payload.preferred_language,
    )
    db.add(user)
    db.flush()

    db.add(UserProfile(user_id=user.id))
    db.add(Wishlist(user_id=user.id, name="My SmartBuy Watchlist"))
    db.add(AuditLog(actor_user_id=user.id, action="USER_REGISTER", resource_type="user", resource_id=str(user.id)))
    db.commit()
    db.refresh(user)

    access = create_access_token(str(user.id), role=user.role)
    refresh = create_refresh_token(str(user.id))
    response.set_cookie(key="access_token", value=access, httponly=True, samesite="lax")
    return TokenResponse(access_token=access, refresh_token=refresh, user=_serialize_user(user))


@router.post("/auth/login", response_model=TokenResponse)
def login(payload: UserLogin, response: Response, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email.lower(), User.is_deleted == False).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")

    access = create_access_token(str(user.id), role=user.role)
    refresh = create_refresh_token(str(user.id))
    response.set_cookie(key="access_token", value=access, httponly=True, samesite="lax")
    db.add(AuditLog(actor_user_id=user.id, action="USER_LOGIN", resource_type="user", resource_id=str(user.id)))
    db.commit()
    return TokenResponse(access_token=access, refresh_token=refresh, user=_serialize_user(user))


@router.post("/auth/logout")
def logout(response: Response):
    response.delete_cookie("access_token")
    return {"status": "logged_out"}


@router.post("/auth/refresh")
def refresh_token(refresh_token: str, db: Session = Depends(get_db)):
    payload = decode_token(refresh_token)
    if not payload or payload.get("type") != "refresh":
        raise HTTPException(status_code=401, detail="Invalid refresh token")
    user = db.query(User).filter(User.id == int(payload["sub"]), User.is_active == True).first()
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    return {"access_token": create_access_token(str(user.id), role=user.role), "token_type": "bearer"}


@router.get("/auth/me")
def get_me(user: User = Depends(get_current_user)):
    return _serialize_user(user)


@router.put("/users/profile")
def update_profile(payload: UserProfileUpdate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if payload.full_name is not None:
        user.full_name = payload.full_name.strip()
    if payload.preferred_language is not None:
        user.preferred_language = payload.preferred_language

    profile = user.profile
    if not profile:
        profile = UserProfile(user_id=user.id)
        db.add(profile)
        db.flush()

    for field in (
        "persona",
        "preferred_cards",
        "preferred_platforms",
        "score_weights",
        "notification_prefs",
        "telegram_chat_id",
        "default_ai_mode",
        "voice_enabled",
        "voice_speed",
    ):
        val = getattr(payload, field)
        if val is not None:
            setattr(profile, field, val)

    db.commit()
    db.refresh(user)
    return _serialize_user(user)


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str = Field(..., min_length=8, max_length=128)


@router.post("/auth/forgot-password")
def forgot_password(payload: ForgotPasswordRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email.lower(), User.is_deleted == False).first()
    if not user:
        return {"status": "ok", "message": "If an account exists for that email, a reset token has been generated."}
    tok = secrets.token_urlsafe(24)
    db.add(
        PasswordResetToken(
            user_id=user.id,
            token=tok,
            expires_at=datetime.now(timezone.utc) + timedelta(minutes=30),
        )
    )
    db.add(AuditLog(actor_user_id=user.id, action="PASSWORD_RESET_REQUEST", resource_type="user", resource_id=str(user.id)))
    db.commit()
    return {
        "status": "ok",
        "message": "Reset token generated (SMTP not configured; demo token returned for verification).",
        "demo_reset_token": tok,
    }


@router.post("/auth/reset-password")
def reset_password(payload: ResetPasswordRequest, db: Session = Depends(get_db)):
    rec = db.query(PasswordResetToken).filter(PasswordResetToken.token == payload.token, PasswordResetToken.used == False).first()
    now = datetime.now(timezone.utc)
    if not rec:
        raise HTTPException(status_code=400, detail="Invalid or expired reset token")
    exp = rec.expires_at.replace(tzinfo=timezone.utc) if rec.expires_at.tzinfo is None else rec.expires_at
    if exp < now:
        raise HTTPException(status_code=400, detail="Reset token has expired")
    user = db.query(User).filter(User.id == rec.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.password_hash = hash_password(payload.new_password)
    rec.used = True
    db.add(AuditLog(actor_user_id=user.id, action="PASSWORD_RESET_COMPLETE", resource_type="user", resource_id=str(user.id)))
    db.commit()
    return {"status": "password_updated"}
