"""@file backend/kafka/incident_event_outbox_publisher.py
@package backend.kafka.incident_event_outbox_publisher
Queries and publishing logic for retrying unpublished incident outbox rows.
"""

from collections.abc import Mapping
from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

from backend.kafka.incident_event_producer import IncidentEventProducer


## @var GET_UNPUBLISHED_INCIDENT_EVENTS_QUERY
## Retrieves unpublished incident events data used by the backend incident workflow.
GET_UNPUBLISHED_INCIDENT_EVENTS_QUERY = text(
    """
    SELECT
        event_id,
        incident_id,
        event_type,
        actor_id,
        actor_role,
        event_data,
        occurred_at
    FROM public.incident_events
    WHERE published_at IS NULL
    ORDER BY occurred_at, id
    LIMIT :batch_size
    """
)

## @var MARK_INCIDENT_EVENT_ATTEMPTED_QUERY
## Marks incident event attempted data used by the backend incident workflow.
MARK_INCIDENT_EVENT_ATTEMPTED_QUERY = text(
    """
    UPDATE public.incident_events
    SET publish_attempts = publish_attempts + 1,
        publish_error = NULL
    WHERE event_id = :event_id
      AND published_at IS NULL
    """
)

## @var MARK_INCIDENT_EVENT_PUBLISHED_QUERY
## Marks incident event published data used by the backend incident workflow.
MARK_INCIDENT_EVENT_PUBLISHED_QUERY = text(
    """
    UPDATE public.incident_events
    SET published_at = now(),
        publish_error = NULL
    WHERE event_id = :event_id
      AND published_at IS NULL
    """
)

## @var RECORD_INCIDENT_EVENT_PUBLISH_ERROR_QUERY
## Records incident event publish error data used by the backend incident workflow.
RECORD_INCIDENT_EVENT_PUBLISH_ERROR_QUERY = text(
    """
    UPDATE public.incident_events
    SET publish_error = :publish_error
    WHERE event_id = :event_id
      AND published_at IS NULL
    """
)


def get_unpublished_incident_events(
    db: Session,
    batch_size: int = 100,
) -> list[Mapping[str, Any]]:
    """
    Return the next unpublished outbox rows in occurrence order.
    @param db Active SQLAlchemy database session.
    @param batch_size Maximum number of database rows to process.

    @return The next unpublished outbox rows ordered for delivery to Kafka.
    """

    return db.execute(
        GET_UNPUBLISHED_INCIDENT_EVENTS_QUERY,
        {"batch_size": batch_size},
    ).mappings().all()


def publish_unpublished_incident_events(
    db: Session,
    producer: IncidentEventProducer,
    batch_size: int = 100,
) -> int:
    """
    Publish one batch of outbox events and return the success count.
    @param db Active SQLAlchemy database session.
    @param producer Kafka producer used to publish the event.
    @param batch_size Maximum number of database rows to process.

    @return The number of events successfully published and marked as published.
    """

    events = get_unpublished_incident_events(db, batch_size)
    published_count = 0

    for event in events:
        event_id = event["event_id"]

        try:
            db.execute(
                MARK_INCIDENT_EVENT_ATTEMPTED_QUERY,
                {"event_id": event_id},
            )
            db.commit()

            producer.publish(event)

            db.execute(
                MARK_INCIDENT_EVENT_PUBLISHED_QUERY,
                {"event_id": event_id},
            )
            db.commit()
            published_count += 1
        except Exception as error:
            db.rollback()
            db.execute(
                RECORD_INCIDENT_EVENT_PUBLISH_ERROR_QUERY,
                {
                    "event_id": event_id,
                    "publish_error": str(error),
                },
            )
            db.commit()

    return published_count
