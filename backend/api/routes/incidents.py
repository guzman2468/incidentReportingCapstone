"""@file backend/api/routes/incidents.py
@package backend.api.routes.incidents
FastAPI endpoints for submitting, assigning, updating, cancelling, and annotating incidents.
"""

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.orm import Session

from backend.api.routes.users import get_active_profile, require_session
from backend.database import get_db
from backend.core.rate_limit import (
    RATE_LIMIT_INCIDENT_MUTATION,
    RATE_LIMIT_INCIDENT_SUBMISSION,
    RATE_LIMIT_NOTE_CREATION,
    RATE_LIMIT_READ,
    limiter,
)
from backend.schemas.incidents import (
    IncidentAssignmentCreate,
    IncidentCreate,
    IncidentReporterUpdate,
    IncidentSubmitted,
    IncidentStatusUpdate,
    IncidentSummary,
    IncidentNote,
    IncidentNoteCreate,
    IncidentMapMarker,
)
from backend.services.incidents import (
    IncidentAssignmentConflict,
    InvalidIncidentAssignment,
    InvalidIncidentStatusTransition,
    InvalidReporterIncidentCancellation,
    ReporterNotFound,
    assign_incident,
    create_incident,
    get_assigned_incident,
    get_assigned_incidents,
    update_assigned_incident_status,
    update_reporter_incident,
    cancel_reporter_incident,
    add_incident_note,
    get_incident_notes,
)
from backend.services.incidents import (
    get_assigner_incidents,
    get_assigner_incident,
    get_nearby_incidents,
    get_reporter_incident,
    get_reporter_incidents,
)

router = APIRouter(prefix="/api/incidents", tags=["incidents"])
## @var INCIDENT_NOT_FOUND_DETAIL
## Shared 404 response detail returned when an incident cannot be found.
INCIDENT_NOT_FOUND_DETAIL = "Incident not found"


def require_reporter(
    email: str = Depends(require_session),
    db: Session = Depends(get_db),
) -> str:
    """
    Allow only active reporter accounts to submit incidents.
    @param email Authenticated or target user email address.
    @param db Active SQLAlchemy database session.

    @return The authenticated reporter email after authorization succeeds.
    """

    profile = get_active_profile(db, email)
    if profile["role"] != "REPORTER":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Reporter access required",
        )

    return email


def require_assigner(
    email: str = Depends(require_session),
    db: Session = Depends(get_db),
) -> str:
    """
    Allow only active assigner accounts to view the incident queue.
    @param email Authenticated or target user email address.
    @param db Active SQLAlchemy database session.

    @return The authenticated assigner email after authorization succeeds.
    """

    profile = get_active_profile(db, email)
    if profile["role"] != "ASSIGNER":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Assigner access required",
        )

    return email


def require_admin(
    email: str = Depends(require_session),
    db: Session = Depends(get_db),
) -> str:
    """
    Allow only active administrators to view every incident.
    @param email Authenticated or target user email address.
    @param db Active SQLAlchemy database session.

    @return The authenticated administrator email after authorization succeeds.
    """

    profile = get_active_profile(db, email)
    if profile["role"] != "ADMIN":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required",
        )

    return email


def require_team_member(
    email: str = Depends(require_session),
    db: Session = Depends(get_db),
) -> str:
    """
    Allow only active aid provider team members to view assigned incidents.
    @param email Authenticated or target user email address.
    @param db Active SQLAlchemy database session.

    @return The authenticated team member email after authorization succeeds.
    """

    profile = get_active_profile(db, email)
    if profile["role"] != "AID_PROVIDER_TEAM_MEMBER":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Aid provider team member access required",
        )

    return email


@router.post("", status_code=status.HTTP_201_CREATED)
@limiter.limit(RATE_LIMIT_INCIDENT_SUBMISSION)
def submit_incident(
    request: Request,
    incident_data: IncidentCreate,
    email: str = Depends(require_reporter),
    db: Session = Depends(get_db),
) -> IncidentSubmitted:
    """
    Create a new incident with NEW status for the authenticated reporter.
    @param request FastAPI request used for routing or rate limiting.
    @param incident_data Value supplied for incident_data.
    @param email Authenticated or target user email address.
    @param db Active SQLAlchemy database session.

    @return A success response confirming that the incident was persisted.
    """

    try:
        return create_incident(db, email, incident_data)
    except ReporterNotFound as error:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Reporter account is not active",
        ) from error


@router.get("/mine")
@limiter.limit(RATE_LIMIT_READ)
def list_my_incidents(
    request: Request,
    email: str = Depends(require_reporter),
    db: Session = Depends(get_db),
) -> list[IncidentSummary]:
    """
    Return incidents submitted by the authenticated reporter.
    @param request FastAPI request used for routing or rate limiting.
    @param email Authenticated or target user email address.
    @param db Active SQLAlchemy database session.

    @return Incident summaries owned by the authenticated reporter.
    """

    return get_reporter_incidents(db, email)


@router.get("/assigner")
@limiter.limit(RATE_LIMIT_READ)
def list_assigner_incidents(
    request: Request,
    _email: str = Depends(require_assigner),
    db: Session = Depends(get_db),
) -> list[IncidentSummary]:
    """
    Return the incident queue for the authenticated assigner.
    @param request FastAPI request used for routing or rate limiting.
    @param _email Value supplied for _email.
    @param db Active SQLAlchemy database session.

    @return Incident summaries available in the assigner queue.
    """

    return get_assigner_incidents(db)


@router.get("/assigner/nearby")
@limiter.limit(RATE_LIMIT_READ)
def list_assigner_nearby_incidents(
    request: Request,
    latitude: float = Query(ge=-90, le=90),
    longitude: float = Query(ge=-180, le=180),
    radius_miles: float = Query(default=25, gt=0, le=25),
    _email: str = Depends(require_assigner),
    db: Session = Depends(get_db),
) -> list[IncidentMapMarker]:
    """
    Return active-work incidents needed for the assigner map.
    @param request FastAPI request used for routing or rate limiting.
    @param latitude Map latitude in degrees.
    @param longitude Map longitude in degrees.
    @param radius_miles Maximum map search radius in miles.
    @param _email Value supplied for _email.
    @param db Active SQLAlchemy database session.

    @return Map markers for nearby incidents requiring assignment work.
    """

    return get_nearby_incidents(
        db,
        latitude,
        longitude,
        radius_miles,
        assigned_work_only=True,
    )


@router.get("/assigner/{incident_reference}")
@limiter.limit(RATE_LIMIT_READ)
def get_assigner_incident_details(
    request: Request,
    incident_reference: str,
    _email: str = Depends(require_assigner),
    db: Session = Depends(get_db),
) -> IncidentSummary:
    """
    Return one incident for the authenticated assigner.
    @param request FastAPI request used for routing or rate limiting.
    @param incident_reference Human-readable incident reference.
    @param _email Value supplied for _email.
    @param db Active SQLAlchemy database session.

    @return The requested incident summary visible to the assigner.
    """

    incident = get_assigner_incident(db, incident_reference)
    if incident is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=INCIDENT_NOT_FOUND_DETAIL,
        )

    return incident


@router.get("/admin")
@limiter.limit(RATE_LIMIT_READ)
def list_admin_incidents(
    request: Request,
    _email: str = Depends(require_admin),
    db: Session = Depends(get_db),
) -> list[IncidentSummary]:
    """
    Return every incident for the authenticated administrator.
    @param request FastAPI request used for routing or rate limiting.
    @param _email Value supplied for _email.
    @param db Active SQLAlchemy database session.

    @return All incident summaries visible to the administrator.
    """

    return get_assigner_incidents(db)


@router.get("/admin/nearby")
@limiter.limit(RATE_LIMIT_READ)
def list_admin_nearby_incidents(
    request: Request,
    latitude: float = Query(ge=-90, le=90),
    longitude: float = Query(ge=-180, le=180),
    radius_miles: float = Query(default=25, gt=0, le=25),
    _email: str = Depends(require_admin),
    db: Session = Depends(get_db),
) -> list[IncidentMapMarker]:
    """
    Return coordinate-valid incidents needed for the administrator map.
    @param request FastAPI request used for routing or rate limiting.
    @param latitude Map latitude in degrees.
    @param longitude Map longitude in degrees.
    @param radius_miles Maximum map search radius in miles.
    @param _email Value supplied for _email.
    @param db Active SQLAlchemy database session.

    @return Map markers for nearby incidents visible to the administrator.
    """

    return get_nearby_incidents(
        db,
        latitude,
        longitude,
        radius_miles,
        assigned_work_only=False,
    )


@router.get("/admin/{incident_reference}")
@limiter.limit(RATE_LIMIT_READ)
def get_admin_incident_details(
    request: Request,
    incident_reference: str,
    _email: str = Depends(require_admin),
    db: Session = Depends(get_db),
) -> IncidentSummary:
    """
    Return one incident for the authenticated administrator.
    @param request FastAPI request used for routing or rate limiting.
    @param incident_reference Human-readable incident reference.
    @param _email Value supplied for _email.
    @param db Active SQLAlchemy database session.

    @return The requested incident summary visible to the administrator.
    """

    incident = get_assigner_incident(db, incident_reference)
    if incident is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=INCIDENT_NOT_FOUND_DETAIL,
        )

    return incident


@router.post("/assign")
@limiter.limit(RATE_LIMIT_INCIDENT_MUTATION)
def assign_incident_to_team(
    request: Request,
    assignment: IncidentAssignmentCreate,
    email: str = Depends(require_assigner),
    db: Session = Depends(get_db),
) -> dict[str, bool]:
    """
    Assign an incident to an active aid provider team.
    @param request FastAPI request used for routing or rate limiting.
    @param assignment Value supplied for assignment.
    @param email Authenticated or target user email address.
    @param db Active SQLAlchemy database session.

    @return A success response confirming the incident assignment.
    """

    try:
        assign_incident(
            db,
            email,
            assignment.incident_reference,
            str(assignment.aid_provider_id),
            str(assignment.team_id),
        )
    except IncidentAssignmentConflict as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error
    except InvalidIncidentAssignment as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        ) from error

    return {"success": True}


@router.get("/assigned-to-me")
@limiter.limit(RATE_LIMIT_READ)
def list_assigned_incidents(
    request: Request,
    email: str = Depends(require_team_member),
    db: Session = Depends(get_db),
) -> list[IncidentSummary]:
    """
    Return incidents assigned to any team containing the authenticated member.
    @param request FastAPI request used for routing or rate limiting.
    @param email Authenticated or target user email address.
    @param db Active SQLAlchemy database session.

    @return Incident summaries assigned to teams containing the authenticated member.
    """

    return get_assigned_incidents(db, email)


@router.get("/assigned-to-me/{incident_reference}")
@limiter.limit(RATE_LIMIT_READ)
def get_assigned_incident_details(
    request: Request,
    incident_reference: str,
    email: str = Depends(require_team_member),
    db: Session = Depends(get_db),
) -> IncidentSummary:
    """
    Return one incident assigned to a team containing the authenticated member.
    @param request FastAPI request used for routing or rate limiting.
    @param incident_reference Human-readable incident reference.
    @param email Authenticated or target user email address.
    @param db Active SQLAlchemy database session.

    @return The requested incident summary assigned to the authenticated member’s team.
    """

    incident = get_assigned_incident(db, email, incident_reference)
    if incident is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Assigned incident not found",
        )

    return incident


@router.patch("/assigned-to-me/{incident_reference}/status")
@limiter.limit(RATE_LIMIT_INCIDENT_MUTATION)
def update_incident_status(
    request: Request,
    incident_reference: str,
    status_update: IncidentStatusUpdate,
    email: str = Depends(require_team_member),
    db: Session = Depends(get_db),
) -> dict[str, bool]:
    """
    Update an assigned incident status for the authenticated team member.
    @param request FastAPI request used for routing or rate limiting.
    @param incident_reference Human-readable incident reference.
    @param status_update Value supplied for status_update.
    @param email Authenticated or target user email address.
    @param db Active SQLAlchemy database session.

    @return A success response confirming the status transition.
    """

    try:
        update_assigned_incident_status(
            db,
            email,
            incident_reference,
            status_update.status,
        )
    except InvalidIncidentAssignment as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        ) from error
    except InvalidIncidentStatusTransition as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error

    return {"success": True}


@router.get("/reference/{incident_reference}")
@limiter.limit(RATE_LIMIT_READ)
def get_my_incident(
    request: Request,
    incident_reference: str,
    email: str = Depends(require_reporter),
    db: Session = Depends(get_db),
) -> IncidentSummary:
    """
    Return one incident by its human-readable number.
    @param request FastAPI request used for routing or rate limiting.
    @param incident_reference Human-readable incident reference.
    @param email Authenticated or target user email address.
    @param db Active SQLAlchemy database session.

    @return The requested incident summary owned by the authenticated reporter.
    """

    incident = get_reporter_incident(db, email, incident_reference)
    if incident is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=INCIDENT_NOT_FOUND_DETAIL,
        )

    return incident


@router.patch("/reference/{incident_reference}")
@limiter.limit(RATE_LIMIT_INCIDENT_MUTATION)
def update_my_incident(
    request: Request,
    incident_reference: str,
    incident_data: IncidentReporterUpdate,
    email: str = Depends(require_reporter),
    db: Session = Depends(get_db),
) -> dict[str, bool]:
    """
    Update severity and description on an incident owned by the reporter.
    @param request FastAPI request used for routing or rate limiting.
    @param incident_reference Human-readable incident reference.
    @param incident_data Value supplied for incident_data.
    @param email Authenticated or target user email address.
    @param db Active SQLAlchemy database session.

    @return A success response confirming the reporter update.
    """

    if incident_data.description is None and incident_data.severity is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="At least one editable incident field is required",
        )

    if not update_reporter_incident(db, email, incident_reference, incident_data):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=INCIDENT_NOT_FOUND_DETAIL,
        )

    return {"success": True}


@router.patch("/reference/{incident_reference}/cancel")
@limiter.limit(RATE_LIMIT_INCIDENT_MUTATION)
def cancel_my_incident(
    request: Request,
    incident_reference: str,
    email: str = Depends(require_reporter),
    db: Session = Depends(get_db),
) -> dict[str, bool]:
    """
    Permanently cancel a NEW, ASSIGNED, or IN_PROGRESS incident owned by the reporter.
    @param request FastAPI request used for routing or rate limiting.
    @param incident_reference Human-readable incident reference.
    @param email Authenticated or target user email address.
    @param db Active SQLAlchemy database session.

    @return A success response confirming the incident cancellation.
    """

    try:
        cancel_reporter_incident(db, email, incident_reference)
    except InvalidReporterIncidentCancellation as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error

    return {"success": True}


@router.post(
    "/reference/{incident_reference}/notes",
    status_code=status.HTTP_201_CREATED,
)
@limiter.limit(RATE_LIMIT_NOTE_CREATION)
def create_incident_note(
    request: Request,
    incident_reference: str,
    note_data: IncidentNoteCreate,
    email: str = Depends(require_session),
    db: Session = Depends(get_db),
) -> IncidentNote:
    """
    Add a note when the authenticated user is an incident stakeholder.
    @param request FastAPI request used for routing or rate limiting.
    @param incident_reference Human-readable incident reference.
    @param note_data Value supplied for note_data.
    @param email Authenticated or target user email address.
    @param db Active SQLAlchemy database session.

    @return The newly created incident note.
    """

    note = add_incident_note(
        db,
        email,
        incident_reference,
        note_data.note,
    )
    if note is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Incident not found or note cannot be added",
        )
    return note


@router.get(
    "/reference/{incident_reference}/notes",
)
@limiter.limit(RATE_LIMIT_READ)
def list_incident_notes(
    request: Request,
    incident_reference: str,
    email: str = Depends(require_session),
    db: Session = Depends(get_db),
) -> list[IncidentNote]:
    """
    Return persisted notes for an incident stakeholder.
    @param request FastAPI request used for routing or rate limiting.
    @param incident_reference Human-readable incident reference.
    @param email Authenticated or target user email address.
    @param db Active SQLAlchemy database session.

    @return Notes visible to the authenticated incident stakeholder.
    """

    notes = get_incident_notes(db, email, incident_reference)
    if notes is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=INCIDENT_NOT_FOUND_DETAIL,
        )
    return notes
