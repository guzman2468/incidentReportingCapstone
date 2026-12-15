"""@file backend/schemas/users.py
@package backend.schemas.users
Pydantic models for registration, login, profiles, account creation, and password changes.
"""

from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field


UserRole = Literal[
    "ADMIN",
    "REPORTER",
    "ASSIGNER",
    "AID_PROVIDER",
    "AID_PROVIDER_TEAM_MEMBER",
]

ProvisionedUserRole = Literal["ADMIN", "REPORTER", "ASSIGNER"]


class UserCreate(BaseModel):
    """
    @class UserCreate
    Input fields for creating a standard user account.
    """

    first_name: str = Field(min_length=0, max_length=50)
    last_name: str = Field(min_length=0, max_length=50)
    email: str = Field(min_length=3, max_length=50, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    password: str = Field(min_length=8, max_length=50)


class AdminUserCreate(UserCreate):
    """
    @class AdminUserCreate
    Input fields an administrator uses to provision an account.
    """

    role: ProvisionedUserRole


class UserLogin(BaseModel):
    """
    @class UserLogin
    Credentials submitted when a user signs in.
    """

    email: str = Field(min_length=3, max_length=50, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    password: str = Field(min_length=1, max_length=50)


class UserProfile(BaseModel):
    """
    @class UserProfile
    Authenticated user details returned to the frontend.
    """

    id: UUID
    email: str
    first_name: str
    last_name: str
    role: UserRole
    must_change_password: bool
    team_name: str | None = None


class UserCreated(BaseModel):
    """
    @class UserCreated
    Response returned after an account is created.
    """

    success: bool = True
    email: str


class UserLoggedIn(BaseModel):
    """
    @class UserLoggedIn
    Response returned after credentials are accepted.
    """

    success: bool = True
    role: UserRole
    must_change_password: bool


class PasswordChange(BaseModel):
    """
    @class PasswordChange
    Current and replacement passwords submitted for a password change.
    """

    current_password: str = Field(min_length=8, max_length=50)
    new_password: str = Field(min_length=8, max_length=50)
