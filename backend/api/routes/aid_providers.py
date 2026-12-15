"""@file backend/api/routes/aid_providers.py
@package backend.api.routes.aid_providers
FastAPI endpoints for listing and managing aid providers, teams, and team-member accounts.
"""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.api.routes.users import get_active_profile, require_session
from backend.database import get_db
from backend.core.rate_limit import (
    RATE_LIMIT_ACCOUNT_PROVISIONING,
    RATE_LIMIT_READ,
    limiter,
)
from backend.schemas.aid_providers import (
    AidProvider,
    AidProviderCreate,
    AidProviderCreated,
    AidProviderTeam,
    AidProviderTeamCreate,
    AidProviderTeamCreated,
    AidProviderTeamMemberAccountCreate,
)
from backend.schemas.users import UserCreated
from backend.services.aid_providers import (
    InvalidAidProviderAssignment,
    create_aid_provider,
    create_aid_provider_team,
    create_aid_provider_team_member_account,
    get_active_aid_providers,
    get_active_aid_provider_teams,
)

router = APIRouter(prefix="/api/aidProviders", tags=["aid-providers"])


def require_admin(email: str, db: Session) -> None:
    """
    Allow only authenticated administrators to use provider management routes.
    @param email Authenticated or target user email address.
    @param db Active SQLAlchemy database session.

    @return None.
    """
    profile = get_active_profile(db, email)
    if profile["role"] != "ADMIN":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin access required")


def require_provider_read_access(email: str, db: Session) -> None:
    """
    Allow administrators and assigners to read provider assignment options.
    @param email Authenticated or target user email address.
    @param db Active SQLAlchemy database session.

    @return None.
    """
    profile = get_active_profile(db, email)
    if profile["role"] not in {"ADMIN", "ASSIGNER"}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Provider assignment access required",
        )


@router.get("")
@limiter.limit(RATE_LIMIT_READ)
def list_active_aid_providers(
    request: Request,
    email: str = Depends(require_session),
    db: Session = Depends(get_db),
) -> list[AidProvider]:
    """
    List active aid providers available for assignment.
    @param request FastAPI request used by the rate limiter.
    @param email Authenticated administrator or assigner email.
    @param db Active database session.

    @return Active aid provider records.
    """
    require_provider_read_access(email, db)
    return get_active_aid_providers(db)


@router.get("/{aid_provider_id}/teams")
@limiter.limit(RATE_LIMIT_READ)
def list_active_aid_provider_teams(
    request: Request,
    aid_provider_id: UUID,
    email: str = Depends(require_session),
    db: Session = Depends(get_db),
) -> list[AidProviderTeam]:
    """
    List active teams belonging to one aid provider.
    @param request FastAPI request used by the rate limiter.
    @param aid_provider_id Provider identifier from the route.
    @param email Authenticated administrator or assigner email.
    @param db Active database session.

    @return Active teams for the selected provider.
    """
    require_provider_read_access(email, db)
    return get_active_aid_provider_teams(db, str(aid_provider_id))


@router.post("", status_code=status.HTTP_201_CREATED)
@limiter.limit(RATE_LIMIT_ACCOUNT_PROVISIONING)
def create_provider(
    request: Request,
    provider_data: AidProviderCreate,
    email: str = Depends(require_session),
    db: Session = Depends(get_db),
) -> AidProviderCreated:
    """
    Create an aid provider after administrator authorization.
    @param request FastAPI request used by the rate limiter.
    @param provider_data Validated provider name and description.
    @param email Authenticated administrator email.
    @param db Active database session.

    @return A provider-creation success response.
    """
    require_admin(email, db)
    try:
        return create_aid_provider(db, provider_data)
    except IntegrityError as error:
        if _is_duplicate_provider_name(error):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An aid provider with that name already exists.",
            ) from error
        raise


@router.post("/teams", status_code=status.HTTP_201_CREATED)
@limiter.limit(RATE_LIMIT_ACCOUNT_PROVISIONING)
def create_provider_team(
    request: Request,
    team_data: AidProviderTeamCreate,
    email: str = Depends(require_session),
    db: Session = Depends(get_db),
) -> AidProviderTeamCreated:
    """
    Create a team under an active aid provider.
    @param request FastAPI request used by the rate limiter.
    @param team_data Validated provider, team name, and description.
    @param email Authenticated administrator email.
    @param db Active database session.

    @return A team-creation success response.
    """
    require_admin(email, db)
    try:
        return create_aid_provider_team(db, team_data)
    except InvalidAidProviderAssignment as error:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error)) from error
    except IntegrityError as error:
        if _is_duplicate_team_name(error):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An aid provider team with that name already exists.",
            ) from error
        raise


@router.post("/teamMembers", status_code=status.HTTP_201_CREATED)
@limiter.limit(RATE_LIMIT_ACCOUNT_PROVISIONING)
def create_team_member_account(
    request: Request,
    account_data: AidProviderTeamMemberAccountCreate,
    email: str = Depends(require_session),
    db: Session = Depends(get_db),
) -> UserCreated:
    """
    Create and assign an aid provider team member account.
    @param request FastAPI request used by the rate limiter.
    @param account_data Validated account and team assignment fields.
    @param email Authenticated administrator email.
    @param db Active database session.

    @return A success response containing the new member email.
    """
    require_admin(email, db)
    try:
        return create_aid_provider_team_member_account(db, account_data)
    except InvalidAidProviderAssignment as error:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error)) from error
    except IntegrityError as error:
        if _is_duplicate_email(error):
            raise _duplicate_email_error() from error
        raise


def _is_duplicate_email(error: IntegrityError) -> bool:
    """
    Identify the users table's duplicate-email constraint violation.
    @param error Value supplied for error.

    @return ``True`` when the database error is the users-email uniqueness violation.
    """
    message = str(error.orig).lower()
    return "users_email_key" in message


def _is_duplicate_provider_name(error: IntegrityError) -> bool:
    """
    Identify the aid provider name uniqueness violation.
    @param error Value supplied for error.

    @return ``True`` when the database error is the provider-name uniqueness violation.
    """
    return "aid_providers_name_unique" in str(error.orig).lower()


def _is_duplicate_team_name(error: IntegrityError) -> bool:
    """
    Identify the aid provider team name uniqueness violation.
    @param error Value supplied for error.

    @return ``True`` when the database error is the team-name uniqueness violation.
    """
    message = str(error.orig).lower()
    return "aid_provider_teams_name_unique" in message


def _duplicate_email_error() -> HTTPException:
    """
    Build the shared duplicate-email API response.

    @return An HTTP 409 response describing the duplicate email conflict.
    """
    return HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail="An account with that email already exists.",
    )
