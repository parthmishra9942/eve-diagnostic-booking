from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.models.enums import UserRole


class UserCreate(BaseModel):
    """Public sign-up. Always creates a regular `USER` - roles cannot be chosen by the caller."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "email": "jane.doe@example.com",
                "full_name": "Jane Doe",
                "password": "Str0ngPassw0rd",
            }
        }
    )

    email: EmailStr = Field(description="Unique e-mail address. Stored lower-cased.", examples=["jane.doe@example.com"])
    full_name: str = Field(min_length=1, max_length=100, description="Display name.", examples=["Jane Doe"])
    password: str = Field(
        min_length=8,
        description="At least 8 characters (max 72 bytes) with one letter and one digit. Stored as a bcrypt hash.",
        examples=["Str0ngPassw0rd"],
    )

    @field_validator("email")
    @classmethod
    def normalise_email(cls, value: str) -> str:
        return value.strip().lower()

    @field_validator("full_name")
    @classmethod
    def strip_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("full_name must not be blank")
        return value

    @field_validator("password")
    @classmethod
    def strong_password(cls, value: str) -> str:
        if len(value.encode()) > 72:
            raise ValueError("password must be at most 72 bytes")
        if not any(c.isalpha() for c in value) or not any(c.isdigit() for c in value):
            raise ValueError("password must contain at least one letter and one digit")
        return value


class UserRead(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": 3,
                "email": "patient@example.com",
                "full_name": "Rahul Sharma",
                "role": "USER",
                "is_active": True,
                "created_at": "2026-12-07T09:30:00Z",
            }
        },
    )

    id: int = Field(description="Primary key.")
    email: str = Field(description="Login e-mail (lower-case).")
    full_name: str
    role: UserRole = Field(description="`USER` can book; `STAFF` / `ADMIN` can also manage the catalogue.")
    is_active: bool = Field(description="Deactivated accounts cannot authenticate.")
    created_at: datetime


class LoginRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={"example": {"email": "patient@example.com", "password": "Patient12345"}}
    )

    email: EmailStr = Field(examples=["patient@example.com"])
    password: str = Field(min_length=1, examples=["Patient12345"])

    @field_validator("email")
    @classmethod
    def normalise_email(cls, value: str) -> str:
        return value.strip().lower()


class TokenResponse(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIzIiwicm9sZSI6IlVTRVIifQ.signature",
                "token_type": "bearer",
                "expires_in": 3600,
            }
        }
    )

    access_token: str = Field(description="Signed JWT. Send it as `Authorization: Bearer <token>`.")
    token_type: str = Field(default="bearer", description="Always `bearer`.")
    expires_in: int = Field(description="Token lifetime in seconds.", examples=[3600])
