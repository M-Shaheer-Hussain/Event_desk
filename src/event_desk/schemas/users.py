from pydantic import (
    BaseModel,
    EmailStr,
    Field,
    field_validator,
    model_validator,
)

from src.event_desk.models.roles_enum import UserRole
from src.event_desk.schemas.auth import validate_gmail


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


class ProfileUpdateRequest(BaseModel):
    full_name: str | None = Field(default=None, min_length=1, max_length=120)
    email: EmailStr | None = None

    @field_validator("full_name")
    @classmethod
    def clean_full_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Full name cannot be blank")
        return cleaned

    @field_validator("email")
    @classmethod
    def require_gmail(cls, value: EmailStr | None) -> str | None:
        if value is None:
            return None
        return validate_gmail(str(value))

    @model_validator(mode="after")
    def require_a_profile_field(self):
        if self.full_name is None and self.email is None:
            raise ValueError("Provide a name or email to update")
        return self


class PasswordChangeRequest(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)

    @field_validator("new_password")
    @classmethod
    def check_password_strength(cls, value: str) -> str:
        return validate_password_strength(value)


class UserRoleUpdateRequest(BaseModel):
    role: UserRole


class UserStatusUpdateRequest(BaseModel):
    is_active: bool
