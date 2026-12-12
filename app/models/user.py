from sqlalchemy import Boolean, Column, Integer, String
from sqlalchemy.orm import declarative_base

Base = declarative_base()


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    role = Column(String, default="Standard User")  # Admin, Researcher, Analyst, Standard User
    is_active = Column(Boolean, default=True)


class PasswordReset(Base):
    __tablename__ = "password_resets"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, index=True, nullable=False)
    code = Column(String, nullable=False)
    expires_at = Column(Integer, nullable=False)  # Unix timestamp


class OtpCode(Base):
    __tablename__ = "otp_codes"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, index=True, nullable=False)
    target_email = Column(String, index=True, nullable=False)
    purpose = Column(String, index=True, nullable=False)  # login, email_change
    code = Column(String, nullable=False)
    expires_at = Column(Integer, nullable=False)  # Unix timestamp
