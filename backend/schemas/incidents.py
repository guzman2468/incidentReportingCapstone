"""@file backend/schemas/incidents.py
@package backend.schemas.incidents
Pydantic models for incident creation, assignment, status changes, notes, and summaries.
"""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field


IncidentSeverity = Literal["LOW", "MEDIUM", "HIGH", "SEVERE", "CRITICAL"]
TeamIncidentStatus = Literal[
    "IN_PROGRESS",
    "RESOLVED",
    "CLOSED",
]


class IncidentCreate(BaseModel):
    """
    @class IncidentCreate
    Fields submitted by a reporter when creating an incident.
    """

    title: str = Field(min_length=1, max_length=50)
    description: str = Field(min_length=1, max_length=500)
    severity: IncidentSeverity
    location: str = Field(min_length=1, max_length=255)


class IncidentAssignmentCreate(BaseModel):
    """
    @class IncidentAssignmentCreate
    Fields required to assign an incident to an aid provider team.
    """

    incident_reference: str = Field(pattern=r"^INC-\d{5}$")
    aid_provider_id: UUID
    team_id: UUID


class IncidentStatusUpdate(BaseModel):
    """
    @class IncidentStatusUpdate
    A status transition submitted by an aid provider team member.
    """

    status: TeamIncidentStatus


class IncidentReporterUpdate(BaseModel):
    """
    @class IncidentReporterUpdate
    Fields a reporter may edit after submitting an incident.
    """

    description: str | None = Field(default=None, min_length=1, max_length=500)
    severity: IncidentSeverity | None = None


class IncidentNoteCreate(BaseModel):
    """
    @class IncidentNoteCreate
    Text submitted by a stakeholder for an incident note.
    """

    note: str = Field(min_length=1, max_length=2000)


class IncidentNote(BaseModel):
    """
    @class IncidentNote
    A note attached to an incident.
    """

    id: UUID
    author_id: UUID
    author_name: str
    author_role: str
    note: str
    created_at: datetime


class IncidentSubmitted(BaseModel):
    """
    @class IncidentSubmitted
    Response returned after a successful incident insert.
    """

    success: bool = True


class IncidentSummary(BaseModel):
    """
    @class IncidentSummary
    Incident fields needed by the reporter dashboard.
    """

    incident_reference: str
    title: str
    description: str
    severity: IncidentSeverity
    location: str
    status: str
    created_at: datetime
    updated_at: datetime
    assigned_at: datetime | None = None
    started_at: datetime | None = None
    resolved_at: datetime | None = None
    closed_at: datetime | None = None
    cancelled_at: datetime | None = None
    assigned_aid_provider_id: UUID | None = None
    assigned_team_id: UUID | None = None
    assigned_provider_name: str | None = None
    assigned_team_name: str | None = None
    assigned_provider_description: str | None = None
    assigned_team_description: str | None = None
    notes: list[IncidentNote] = Field(default_factory=list)


class IncidentMapMarker(BaseModel):
    """
    @class IncidentMapMarker
    Minimal incident data needed to render nearby map markers.
    """

    incident_reference: str
    title: str
    status: str
    location: str
    latitude: float
    longitude: float
