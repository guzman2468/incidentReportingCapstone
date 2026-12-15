"""@file backend/kafka/incident_event_consumer.py
@package backend.kafka.incident_event_consumer
Kafka deserializers and the consumer loop that routes incident events to connected clients.
"""

import asyncio
import json
from collections.abc import Mapping
from typing import Any, Protocol

from kafka import KafkaConsumer
from kafka.serializer import Deserializer

from backend.kafka.config import (
    KAFKA_BOOTSTRAP_SERVERS,
    KAFKA_CONSUMER_GROUP,
    KAFKA_TOPIC,
)


class IncidentEventKeyDeserializer(Deserializer):
    """
    @class IncidentEventKeyDeserializer
    Deserialize incident IDs used as Kafka message keys.
    """

    def deserialize(
        self,
        topic: str,
        headers: list[tuple[str, bytes]],
        value: bytes | None,
    ) -> str | None:
        """
        Decode a Kafka key into text.
        @param topic Kafka topic containing the message.
        @param headers Kafka message headers.
        @param value Raw key bytes, or ``None`` for a keyless message.

        @return The decoded key, or ``None`` when no key was supplied.
        """
        if value is None:
            return None

        return value.decode("utf-8")


class IncidentEventValueDeserializer(Deserializer):
    """
    @class IncidentEventValueDeserializer
    Deserialize JSON Kafka values into Python dictionaries.
    """

    def deserialize(
        self,
        topic: str,
        headers: list[tuple[str, bytes]],
        value: bytes | None,
    ) -> dict[str, Any] | None:
        """
        Decode a JSON Kafka value into a dictionary.
        @param topic Kafka topic containing the message.
        @param headers Kafka message headers.
        @param value Raw JSON bytes, or ``None`` for an empty message.

        @return The decoded event dictionary, or ``None`` for an empty message.
        """
        if value is None:
            return None

        return json.loads(value.decode("utf-8"))


# base interface for a router, see connection_manager.py for the real implementation.
# think of this as a interface in java terms
class IncidentEventRouter(Protocol):
    """
    @class IncidentEventRouter
    Route a consumed incident event to authorized backend clients.
    """

    async def route_event(self, event: Mapping[str, Any]) -> None:
        """
        Route one consumed event to authorized clients.
        @param event Decoded incident event payload.

        @return Nothing. Implementations deliver the event asynchronously.
        """


def create_incident_event_consumer() -> KafkaConsumer:
    """
    Create the manually committed incident event Kafka consumer.

    @return A Kafka consumer configured for the incident event topic.
    """

    return KafkaConsumer(
        KAFKA_TOPIC,
        bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS,
        group_id=KAFKA_CONSUMER_GROUP,
        auto_offset_reset="earliest",
        enable_auto_commit=False,
        key_deserializer=IncidentEventKeyDeserializer(),
        value_deserializer=IncidentEventValueDeserializer(),
    )


async def consume_incident_events(
    event_router: IncidentEventRouter,
    stop_event: asyncio.Event,
) -> None:
    """
    Consume events, route them, and commit offsets after successful routing.
    @param event_router Object that routes consumed events to clients.
    @param stop_event Asyncio event used to request worker shutdown.

    @return None.
    """

    consumer = create_incident_event_consumer()

    try:
        while not stop_event.is_set():
            records = await asyncio.to_thread(
                consumer.poll,
                timeout_ms=500,
            )

            for messages in records.values():
                for message in messages:
                    if message.value is None:
                        continue

                    # if the message is not None (e.g. contains data)
                    # we have to prepare to send this message to active connections to web socket
                    await event_router.route_event(message.value)

            if records:
                await asyncio.to_thread(consumer.commit)
    finally:
        await asyncio.to_thread(consumer.close)
