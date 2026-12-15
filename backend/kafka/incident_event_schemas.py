"""@file backend/kafka/incident_event_schemas.py
@package backend.kafka.incident_event_schemas
Pydantic payload models for submitted, assigned, updated, and note-added incident events.
"""

from datetime import datetime
from typing import Annotated, Literal, Union
from uuid import UUID

from pydantic import BaseModel, Field

from backend.schemas.incidents import IncidentSeverity
from backend.schemas.users import UserRole


IncidentEventType = Literal[
    "IncidentSubmitted",
    "IncidentAssigned",
    "IncidentUpdated",
    "IncidentNoteAdded",
]

IncidentStatus = Literal[
    "NEW",
    "ASSIGNED",
    "IN_PROGRESS",
    "RESOLVED",
    "CLOSED",
    "CANCELLED",
]


class IncidentSubmittedEventData(BaseModel):
    """
    @class IncidentSubmittedEventData
    Incident data published after a reporter submits an incident.
    """

    incident_reference: str
    title: str
    description: str
    severity: IncidentSeverity
    location: str
    status: Literal["NEW"]


class IncidentAssignedEventData(BaseModel):
    """
    @class IncidentAssignedEventData
    Assignment data published after an incident is assigned to a team.
    """

    incident_reference: str
    aid_provider_id: UUID
    team_id: UUID
    status: Literal["ASSIGNED"]


class IncidentUpdatedEventData(BaseModel):
    """
    @class IncidentUpdatedEventData
    Data published after an incident is updated.
    """

    incident_reference: str
    old_status: IncidentStatus
    new_status: IncidentStatus
    description: str | None = None
    severity: IncidentSeverity | None = None


class IncidentNoteAddedEventData(BaseModel):
    """
    @class IncidentNoteAddedEventData
    Note data published after a stakeholder adds an incident note.
    """

    incident_reference: str
    actor_name: str
    actor_role: str
    message: str
    created_at: datetime


class IncidentSubmittedEvent(BaseModel):
    """
    @class IncidentSubmittedEvent
    Kafka event emitted after a new incident is committed.
    """

    incident_id: UUID
    event_type: Literal["IncidentSubmitted"]
    actor_id: UUID | None = None
    actor_role: UserRole | None = None
    event_data: IncidentSubmittedEventData


class IncidentAssignedEvent(BaseModel):
    """
    @class IncidentAssignedEvent
    Kafka event emitted after an incident assignment is committed.
    """

    incident_id: UUID
    event_type: Literal["IncidentAssigned"]
    actor_id: UUID | None = None
    actor_role: UserRole | None = None
    event_data: IncidentAssignedEventData


class IncidentUpdatedEvent(BaseModel):
    """
    @class IncidentUpdatedEvent
    Kafka event emitted after an incident status update is committed.
    """

    incident_id: UUID
    event_type: Literal["IncidentUpdated"]
    actor_id: UUID | None = None
    actor_role: UserRole | None = None
    event_data: IncidentUpdatedEventData


class IncidentNoteAddedEvent(BaseModel):
    """
    @class IncidentNoteAddedEvent
    Kafka event emitted after an incident note is committed.
    """

    incident_id: UUID
    event_type: Literal["IncidentNoteAdded"]
    actor_id: UUID
    actor_role: UserRole
    event_data: IncidentNoteAddedEventData


IncidentEvent = Annotated[
    Union[
        IncidentSubmittedEvent,
        IncidentAssignedEvent,
        IncidentUpdatedEvent,
        IncidentNoteAddedEvent,
    ],
    Field(discriminator="event_type"),
]
