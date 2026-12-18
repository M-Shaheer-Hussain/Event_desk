from datetime import datetime
from uuid import UUID

from pydantic import AliasPath, BaseModel, ConfigDict, EmailStr, Field, field_validator

from src.event_desk.models.roles_enum import UserRole


def validate_password_strength(value: str) -> str:
    requirements = (
        (len(value) >= 8, "at least 8 characters long"),
        (any(char.islower() for char in value), "at least one lowercase letter"),
        (any(char.isupper() for char in value), "at least one uppercase letter"),
        (any(char.isdigit() for char in value), "at least one number"),
        (
            any(not char.isalnum() and not char.isspace() for char in value),
            "at least one special character",
        ),
    )
    missing = [description for passed, description in requirements if not passed]
    if missing:
        raise ValueError("Password must contain " + ", ".join(missing))
    return value


def validate_gmail(value: str) -> str:
    """Normalize and enforce EventDesk's intentional @gmail.com-only email policy.

    All user accounts (attendees, organizers, and the bootstrapped admin) are
    restricted to @gmail.com addresses across registration, login, and profile updates.
    """
    normalized = value.strip().lower()
    if not normalized.endswith("@gmail.com"):
        raise ValueError("Email address must end with @gmail.com")
    return normalized

class RegisterRequest(BaseModel):
    full_name: str = Field(min_length=1, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8,max_length=128)
    role: UserRole = UserRole.ATTENDEE

    @field_validator("full_name")
    @classmethod
    def clean_full_name(cls, v: str):
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Full name cannot be blank")
        return cleaned

    @field_validator("email")
    @classmethod
    def check_gmail_domain(cls, v: EmailStr):
        return validate_gmail(str(v))

    @field_validator("role")
    @classmethod
    def restrict_public_signup_to_attendees(cls, value: UserRole):
        if value != UserRole.ATTENDEE:
            raise ValueError(
                "Only attendees can register. An admin must assign the organizer role."
            )
        return value

    @field_validator("password")
    @classmethod
    def check_password_strength(cls, v: str) -> str:
        return validate_password_strength(v)

class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    full_name: str
    email: str
    #Alias Path extracts nested values from a dictionary
    role: UserRole = Field(validation_alias=AliasPath("role", "role_type"))
    is_active: bool
    created_at: datetime
    deleted_at: datetime | None = None


class UserPageResponse(BaseModel):
    items: list[UserResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, v: EmailStr) -> str:
        return validate_gmail(str(v))


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int

class RefreshRequest(BaseModel):
    refresh_token: str = Field(min_length=1)

class LogoutRequest(BaseModel):
    refresh_token: str = Field(min_length=1)
