"""@file backend/services/users.py
@package backend.services.users
Database operations for user creation, authentication, profile lookup, and password changes.
"""

from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.core.security import hash_password, verify_password
from backend.schemas.users import PasswordChange, UserCreate, UserLogin

## @var CREATE_USER_QUERY
## Inserts or creates user data used by the backend incident workflow.
CREATE_USER_QUERY = text(
    """
    INSERT INTO public.users (
        email, password_hash, first_name, last_name, role,
        is_active, must_change_password
    )
    VALUES (
        :email, :password_hash, :first_name, :last_name, :role,
        true, :must_change_password
    )
    """
)

## @var AUTHENTICATE_USER_QUERY
## Retrieves authentication user data used by the backend incident workflow.
AUTHENTICATE_USER_QUERY = text(
    """
    SELECT email, password_hash, first_name, last_name, role, is_active,
           must_change_password
    FROM public.users
    WHERE email = :email
    """
)

## @var GET_USER_PROFILE_QUERY
## Retrieves user profile data used by the backend incident workflow.
GET_USER_PROFILE_QUERY = text(
    """
    SELECT
        users.id,
        users.email,
        users.first_name,
        users.last_name,
        users.role,
        users.must_change_password,
        aid_provider_teams.name AS team_name
    FROM public.users
    LEFT JOIN public.team_members
        ON team_members.user_id = users.id
    LEFT JOIN public.aid_provider_teams
        ON aid_provider_teams.id = team_members.team_id
    WHERE users.email = :email
      AND users.is_active = true
    """
)

## @var GET_PASSWORD_HASH_QUERY
## Retrieves password hash data used by the backend incident workflow.
GET_PASSWORD_HASH_QUERY = text(
    """
    SELECT password_hash
    FROM public.users
    WHERE email = :email
      AND is_active = true
    """
)

## @var UPDATE_PASSWORD_QUERY
## Updates password data used by the backend incident workflow.
UPDATE_PASSWORD_QUERY = text(
    """
    UPDATE public.users
    SET password_hash = :password_hash,
        must_change_password = false
    WHERE email = :email
    """
)


class EmailAlreadyRegistered(Exception):
    """
    @class EmailAlreadyRegistered
    Raised when a user attempts to register an existing email address.
    """


class InvalidCredentials(Exception):
    """
    @class InvalidCredentials
    Raised when login credentials do not match an existing user.
    """


def create_user(
    db: Session,
    user_data: UserCreate,
    role: str = "REPORTER",
    must_change_password: bool = False,
) -> dict[str, int | str]:
    """
    Hash the password and insert a user into the existing public.users table.
    @param db Active SQLAlchemy database session.
    @param user_data Validated account fields.
    @param role Value supplied for role.
    @param must_change_password Value supplied for must_change_password.

    @return A mapping containing the newly created user email.
    """
    first_name = user_data.first_name.strip().lower()
    last_name = user_data.last_name.strip().lower()

    try:
        db.execute(
            CREATE_USER_QUERY,
            {
                "email": user_data.email,
                "password_hash": hash_password(user_data.password),
                "first_name": first_name,
                "last_name": last_name,
                "role": role,
                "must_change_password": must_change_password,
            },
        )

        db.commit()
    except IntegrityError as error:
        db.rollback()
        # The table's unique constraint is the authoritative duplicate check.
        if "users_email_key" in str(error.orig) or "duplicate key" in str(error.orig).lower():
            raise EmailAlreadyRegistered from error
        raise

    return {"email": user_data.email}


def authenticate_user(db: Session, login_data: UserLogin) -> dict[str, int | str]:
    """
    Verify login credentials without exposing whether an email exists.
    @param db Active SQLAlchemy database session.
    @param login_data Validated login credentials.

    @return The authenticated user profile needed to create a session.
    """
    row = db.execute(
        AUTHENTICATE_USER_QUERY,
        {"email": login_data.email},
    ).mappings().one_or_none()

    if (
        row is None
        or not row["is_active"]
        or not verify_password(login_data.password, row["password_hash"])
    ):
        raise InvalidCredentials

    return {
        "email": row["email"],
        "first_name": row["first_name"],
        "last_name": row["last_name"],
        "role": row["role"],
        "must_change_password": row["must_change_password"],
    }


def get_user_profile(db: Session, email: str) -> dict[str, str | bool] | None:
    """
    Return an active user's profile from the database.
    @param db Active SQLAlchemy session.
    @param email Email address used to locate the account.

    @return The profile mapping, or ``None`` when no active account exists.
    """
    row = db.execute(
        GET_USER_PROFILE_QUERY,
        {"email": email},
    ).mappings().one_or_none()
    return dict(row) if row else None


def change_password(db: Session, email: str, password_data: PasswordChange) -> None:
    """
    Verify the current password and persist a replacement password.
    @param db Active SQLAlchemy session.
    @param email Email address of the account being updated.
    @param password_data Current and replacement password values.

    @return Nothing. The database transaction is committed on success.

    @throws InvalidCredentials: If the account is missing or the current password is wrong.
    """
    row = db.execute(
        GET_PASSWORD_HASH_QUERY,
        {"email": email},
    ).mappings().one_or_none()

    if row is None or not verify_password(password_data.current_password, row["password_hash"]):
        raise InvalidCredentials

    db.execute(
        UPDATE_PASSWORD_QUERY,
        {"email": email, "password_hash": hash_password(password_data.new_password)},
    )
    db.commit()
