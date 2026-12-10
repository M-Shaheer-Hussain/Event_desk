from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


def validate_gmail(value: str):
    normalized = value.strip()
    if not normalized.endswith("@gmail.com"):
        raise ValueError("Email address must end with @gmail.com")
    return normalized

class RegisterRequest(BaseModel):
    full_name: str = Field(min_length=1, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8,max_length=128)

    @field_validator("full_name")
    @classmethod
    def clean_full_name(cls, v: str):
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Full name cannot be blank")
        return cleaned

    @field_validator("email")
    @classmethod
    def check_gmail_domain(cls, v: EmailStr) -> str:
        return validate_gmail(str(v))

    @field_validator("password")
    @classmethod
    def check_password_strength(cls, v: str) -> str:
        requirements = (
            (len(v) >= 8, "at least 8 characters long"),
            (any(char.islower() for char in v), "at least one lowercase letter"),
            (any(char.isupper() for char in v), "at least one uppercase letter"),
            (any(char.isdigit() for char in v), "at least one number"),
            (any(not char.isalnum() and not char.isspace() for char in v),"at least one special character",)
        )
        missing = [description for passed, description in requirements if not passed]
        if missing:
            raise ValueError("Password must contain " + ", ".join(missing))
        return v

class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    full_name: str
    email: str
    created_at: datetime


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, v: EmailStr) -> str:
        return str(v).strip()



class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int

class RefreshRequest(BaseModel):
    refresh_token: str = Field(min_length=1)

class LogoutRequest(BaseModel):
    refresh_token: str = Field(min_length=1)
