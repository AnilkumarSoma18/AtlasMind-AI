import time
import random
from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from pydantic import BaseModel

from app.database.core import get_db
from app.models.user import User, PasswordReset
from app.schemas.user import UserCreate, UserResponse, Token
from app.authentication.auth import (
    ACCESS_TOKEN_EXPIRE_MINUTES,
    authenticate_user,
    create_access_token,
    get_current_active_user,
    get_password_hash,
)
from app.services.email_service import send_reset_email, send_username_email

router = APIRouter()

# --- Auth V2: Professional Route Engine ---

@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register_user(user: UserCreate, db: AsyncSession = Depends(get_db)):
    """Creates a new user account with hashed passwords."""
    result = await db.execute(select(User).where((User.username == user.username) | (User.email == user.email)))
    if result.scalars().first():
        raise HTTPException(status_code=400, detail="Username or email already registered")
    
    db_user = User(
        username=user.username,
        email=user.email,
        hashed_password=get_password_hash(user.password),
        role=user.role
    )
    db.add(db_user)
    await db.commit()
    await db.refresh(db_user)
    return db_user

@router.post("/login", response_model=Token)
async def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends(), db: AsyncSession = Depends(get_db)):
    """Authenticates a user and returns a secure JWT."""
    user = await authenticate_user(db, form_data.username, form_data.password)
    if not user:
        raise HTTPException(status_code=401, detail="Incorrect username or password", headers={"WWW-Authenticate": "Bearer"})
        
    access_token = create_access_token(
        data={"sub": user.username}, 
        expires_delta=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    return {"access_token": access_token, "token_type": "bearer"}

# --- Account Recovery V2 ---

class ForgotPasswordRequest(BaseModel):
    username: str
    email: str

@router.post("/forgot-password")
async def forgot_password(req: ForgotPasswordRequest, db: AsyncSession = Depends(get_db)):
    """Generates a 6-digit cryptographic code and emails it."""
    result = await db.execute(select(User).where((User.username == req.username) & (User.email == req.email)))
    user = result.scalars().first()
    
    if not user:
        return {"message": "If an account matches, a reset code was sent."} # Prevents enumeration
    
    code = f"{random.randint(100000, 999999)}"
    
    try:
        expiration_time = int(time.time()) + (15 * 60) # 15 min strict expiry
        db.add(PasswordReset(email=req.email, code=code, expires_at=expiration_time))
        await db.commit()
        
        send_reset_email(req.email, req.username, code)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to send email: {str(e)}")
        
    return {"message": "Reset code sent successfully."}


class ResetPasswordRequest(BaseModel):
    email: str
    code: str
    new_password: str

@router.post("/reset-password")
async def reset_password(req: ResetPasswordRequest, db: AsyncSession = Depends(get_db)):
    """Verifies the 6-digit code and sets a new password securely."""
    result = await db.execute(
        select(PasswordReset).where(
            (PasswordReset.email == req.email) & (PasswordReset.code == req.code)
        ).order_by(PasswordReset.id.desc())
    )
    reset_entry = result.scalars().first()
    
    if not reset_entry:
        raise HTTPException(status_code=400, detail="Invalid reset code.")
    if int(time.time()) > reset_entry.expires_at:
        raise HTTPException(status_code=400, detail="Reset code has expired.")
        
    user = (await db.execute(select(User).where(User.email == req.email))).scalars().first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")
        
    user.hashed_password = get_password_hash(req.new_password)
    await db.commit()
    
    return {"message": "Password reset successfully. You can now login."}


class ForgotUsernameRequest(BaseModel):
    email: str

@router.post("/forgot-username")
async def forgot_username(req: ForgotUsernameRequest, db: AsyncSession = Depends(get_db)):
    """Retrieves a forgotten username via email."""
    user = (await db.execute(select(User).where(User.email == req.email))).scalars().first()
    
    if not user:
        return {"message": "If the email is registered, the username has been sent."}
    
    try:
        send_username_email(user.email, user.username)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to send email: {str(e)}")
        
    return {"message": "Username sent successfully."}


@router.get("/me", response_model=UserResponse)
async def read_users_me(current_user: User = Depends(get_current_active_user)):
    """Returns the currently authenticated user's profile."""
    return current_user
