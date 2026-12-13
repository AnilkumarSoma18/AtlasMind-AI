import random
import time
from datetime import timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel, EmailStr
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.authentication.auth import (
    ACCESS_TOKEN_EXPIRE_MINUTES,
    authenticate_user,
    create_access_token,
    get_current_active_user,
    get_password_hash,
    verify_password,
)
from app.database.core import get_db
from app.models.user import OtpCode, PasswordReset, User
from app.schemas.user import Token, UserCreate, UserResponse
from app.services.email_service import send_otp_email, send_reset_email, send_username_email

router = APIRouter()


def _mask_email(email: str) -> str:
    """Return a privacy-preserving masked email hint (e.g., so******@gmail.com)."""
    if "@" not in email:
        return "***"
    local, domain = email.split("@", 1)
    visible = local[:2] if len(local) > 2 else local[:1]
    return f"{visible}{'*' * max(4, len(local) - len(visible))}@{domain}"


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register_user(user: UserCreate, db: AsyncSession = Depends(get_db)):
    """Create a new user account with a bcrypt-hashed password."""
    result = await db.execute(
        select(User).where((User.username == user.username) | (User.email == user.email))
    )
    if result.scalars().first():
        raise HTTPException(status_code=400, detail="Username or email already registered")

    db_user = User(
        username=user.username,
        email=user.email,
        hashed_password=get_password_hash(user.password),
        role=user.role,
    )
    db.add(db_user)
    await db.commit()
    await db.refresh(db_user)
    return db_user


@router.post("/login", response_model=Token)
async def login_for_access_token(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(get_db),
):
    """Authenticate a user by username or email and return a signed JWT."""
    user = await authenticate_user(db, form_data.username, form_data.password)
    if not user:
        raise HTTPException(
            status_code=401,
            detail="Incorrect username/email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token = create_access_token(
        data={"sub": user.username},
        expires_delta=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES),
    )
    return {"access_token": access_token, "token_type": "bearer"}


class ForgotPasswordRequest(BaseModel):
    email: Optional[str] = None
    username: Optional[str] = None


@router.post("/forgot-password")
async def forgot_password(req: ForgotPasswordRequest, db: AsyncSession = Depends(get_db)):
    """Generate a 6-digit verification code and email it using email or username."""
    target = (req.email or req.username or "").strip()
    if not target:
        raise HTTPException(status_code=400, detail="Please provide your registered email or username.")

    if req.email and req.username:
        query = select(User).where((User.email == req.email.strip()) & (User.username == req.username.strip()))
    else:
        query = select(User).where((User.email == target) | (User.username == target))

    user = (await db.execute(query)).scalars().first()
    if not user:
        return {
            "sent": False,
            "message": "No account found with that email or username. Please register under 'Create Account' first.",
        }

    code = f"{random.randint(100000, 999999)}"
    expiration_time = int(time.time()) + (15 * 60)

    db.add(PasswordReset(email=user.email, code=code, expires_at=expiration_time))
    await db.commit()

    try:
        send_reset_email(user.email, user.username, code)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to send email: {exc}")

    return {"sent": True, "message": "Reset code sent successfully.", "masked_email": _mask_email(user.email)}


class ResetPasswordRequest(BaseModel):
    email: str
    code: str
    new_password: str


@router.post("/reset-password")
async def reset_password(req: ResetPasswordRequest, db: AsyncSession = Depends(get_db)):
    """Verify the 6-digit code (by email or username) and update the password."""
    identifier = req.email.strip()
    user = (
        await db.execute(select(User).where((User.email == identifier) | (User.username == identifier)))
    ).scalars().first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")

    result = await db.execute(
        select(PasswordReset)
        .where((PasswordReset.email == user.email) & (PasswordReset.code == req.code.strip()))
        .order_by(PasswordReset.id.desc())
    )
    reset_entry = result.scalars().first()

    if not reset_entry:
        raise HTTPException(status_code=400, detail="Invalid reset code.")
    if int(time.time()) > reset_entry.expires_at:
        raise HTTPException(status_code=400, detail="Reset code has expired.")

    user.hashed_password = get_password_hash(req.new_password)
    await db.execute(delete(PasswordReset).where(PasswordReset.email == user.email))
    await db.commit()

    return {"message": "Password reset successfully. You can now login with your new credentials."}


class ForgotUsernameRequest(BaseModel):
    email: str


@router.post("/forgot-username")
async def forgot_username(req: ForgotUsernameRequest, db: AsyncSession = Depends(get_db)):
    """Email the registered username to the user's email address."""
    user = (await db.execute(select(User).where(User.email == req.email.strip()))).scalars().first()
    if not user:
        return {"message": "If the email is registered, the username has been sent."}

    try:
        send_username_email(user.email, user.username)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to send email: {exc}")

    return {"message": "Username sent successfully."}


class ForgotEmailRequest(BaseModel):
    username: str


@router.post("/forgot-email")
async def forgot_email(req: ForgotEmailRequest, db: AsyncSession = Depends(get_db)):
    """Return a masked hint of the email registered to a username."""
    user = (await db.execute(select(User).where(User.username == req.username.strip()))).scalars().first()
    if not user:
        return {"message": "If that username exists, check your registered inbox.", "masked_email": None}
    return {
        "message": "Found registered email hint.",
        "masked_email": _mask_email(user.email),
    }


@router.get("/me", response_model=UserResponse)
async def read_users_me(current_user: User = Depends(get_current_active_user)):
    """Return the currently authenticated user's profile."""
    return current_user


class ProfileUpdateRequest(BaseModel):
    new_username: Optional[str] = None
    new_email: Optional[EmailStr] = None
    current_password: Optional[str] = None
    new_password: Optional[str] = None


@router.put("/profile")
async def update_profile(
    req: ProfileUpdateRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Allow an authenticated user to update username, email, or password."""
    user = (await db.execute(select(User).where(User.id == current_user.id))).scalars().first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")

    if req.new_username and req.new_username.strip() != user.username:
        candidate = req.new_username.strip()
        conflict = (await db.execute(select(User).where(User.username == candidate))).scalars().first()
        if conflict:
            raise HTTPException(status_code=400, detail="That username is already taken.")
        user.username = candidate

    if req.new_email and req.new_email.strip() != user.email:
        candidate_email = req.new_email.strip()
        conflict = (await db.execute(select(User).where(User.email == candidate_email))).scalars().first()
        if conflict:
            raise HTTPException(status_code=400, detail="That email is already registered.")
        user.email = candidate_email

    if req.new_password:
        if not req.current_password or not verify_password(req.current_password, user.hashed_password):
            raise HTTPException(status_code=400, detail="Current password is incorrect.")
        if len(req.new_password) < 6:
            raise HTTPException(status_code=400, detail="New password must be at least 6 characters.")
        user.hashed_password = get_password_hash(req.new_password)

    await db.commit()
    await db.refresh(user)

    new_token = create_access_token(
        data={"sub": user.username},
        expires_delta=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES),
    )
    return {
        "message": "Credentials updated successfully.",
        "access_token": new_token,
        "user": {
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "role": user.role,
        },
    }


class SendLoginOtpRequest(BaseModel):
    identifier: str


@router.post("/send-login-otp")
async def send_login_otp(req: SendLoginOtpRequest, db: AsyncSession = Depends(get_db)):
    """Send a 6-digit passwordless sign-in OTP to the user's registered email."""
    target = req.identifier.strip()
    user = (
        await db.execute(select(User).where((User.email == target) | (User.username == target)))
    ).scalars().first()
    if not user:
        return {
            "sent": False,
            "message": "No account found with that email or username. Please register under 'Create Account' first.",
        }

    code = f"{random.randint(100000, 999999)}"
    expires_at = int(time.time()) + (10 * 60)
    db.add(
        OtpCode(
            user_id=user.id,
            target_email=user.email,
            purpose="login",
            code=code,
            expires_at=expires_at,
        )
    )
    await db.commit()

    try:
        send_otp_email(user.email, user.username, code, purpose="Sign In")
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to send OTP email: {exc}")

    return {"sent": True, "message": "Login OTP sent to your registered email.", "masked_email": _mask_email(user.email)}


class VerifyLoginOtpRequest(BaseModel):
    identifier: str
    code: str


@router.post("/login-otp", response_model=Token)
async def login_with_otp(req: VerifyLoginOtpRequest, db: AsyncSession = Depends(get_db)):
    """Verify a 6-digit login OTP and issue a signed JWT."""
    target = req.identifier.strip()
    user = (
        await db.execute(select(User).where((User.email == target) | (User.username == target)))
    ).scalars().first()
    if not user:
        raise HTTPException(status_code=401, detail="Invalid account or OTP.")

    entry = (
        await db.execute(
            select(OtpCode)
            .where(
                (OtpCode.user_id == user.id)
                & (OtpCode.purpose == "login")
                & (OtpCode.code == req.code.strip())
            )
            .order_by(OtpCode.id.desc())
        )
    ).scalars().first()

    if not entry:
        raise HTTPException(status_code=400, detail="Invalid OTP code.")
    if int(time.time()) > entry.expires_at:
        raise HTTPException(status_code=400, detail="OTP code has expired.")

    await db.execute(delete(OtpCode).where((OtpCode.user_id == user.id) & (OtpCode.purpose == "login")))
    await db.commit()

    access_token = create_access_token(
        data={"sub": user.username},
        expires_delta=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES),
    )
    return {"access_token": access_token, "token_type": "bearer"}


class RequestEmailResetOtp(BaseModel):
    username: str
    password: str
    new_email: EmailStr


@router.post("/request-email-reset-otp")
async def request_email_reset_otp(req: RequestEmailResetOtp, db: AsyncSession = Depends(get_db)):
    """Verify current username+password and email a 6-digit OTP to a new email address."""
    user = await authenticate_user(db, req.username.strip(), req.password)
    if not user:
        raise HTTPException(status_code=401, detail="Incorrect username or current password.")

    new_email = req.new_email.strip()
    conflict = (await db.execute(select(User).where(User.email == new_email))).scalars().first()
    if conflict and conflict.id != user.id:
        raise HTTPException(status_code=400, detail="That email is already linked to another account.")

    code = f"{random.randint(100000, 999999)}"
    expires_at = int(time.time()) + (10 * 60)
    db.add(
        OtpCode(
            user_id=user.id,
            target_email=new_email,
            purpose="email_change",
            code=code,
            expires_at=expires_at,
        )
    )
    await db.commit()

    try:
        send_otp_email(new_email, user.username, code, purpose="Update Email")
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to send OTP email: {exc}")

    return {"message": f"6-digit OTP sent to {new_email}."}


class ConfirmEmailResetOtp(BaseModel):
    username: str
    new_email: EmailStr
    code: str


@router.post("/confirm-email-reset-otp", response_model=Token)
async def confirm_email_reset_otp(req: ConfirmEmailResetOtp, db: AsyncSession = Depends(get_db)):
    """Verify the 6-digit OTP sent to the new email, update the user's email, and issue a JWT."""
    user = (await db.execute(select(User).where(User.username == req.username.strip()))).scalars().first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")

    new_email = req.new_email.strip()
    entry = (
        await db.execute(
            select(OtpCode)
            .where(
                (OtpCode.user_id == user.id)
                & (OtpCode.target_email == new_email)
                & (OtpCode.purpose == "email_change")
                & (OtpCode.code == req.code.strip())
            )
            .order_by(OtpCode.id.desc())
        )
    ).scalars().first()

    if not entry:
        raise HTTPException(status_code=400, detail="Invalid OTP code.")
    if int(time.time()) > entry.expires_at:
        raise HTTPException(status_code=400, detail="OTP code has expired.")

    user.email = new_email
    await db.execute(delete(OtpCode).where((OtpCode.user_id == user.id) & (OtpCode.purpose == "email_change")))
    await db.commit()

    access_token = create_access_token(
        data={"sub": user.username},
        expires_delta=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES),
    )
    return {"access_token": access_token, "token_type": "bearer"}
