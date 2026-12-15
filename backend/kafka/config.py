"""@file backend/kafka/config.py
@package backend.kafka.config
Environment parsing for Kafka brokers, the incident-event topic, and the consumer group.
"""

import os

from dotenv import load_dotenv

load_dotenv()


def _get_bootstrap_servers() -> list[str]:
    """
    Parse the comma-separated Kafka broker list from the environment.

    @return Non-empty, whitespace-trimmed Kafka broker addresses.
    """
    raw_servers = os.getenv(
        "KAFKA_BOOTSTRAP_SERVERS",
        "localhost:9092",
    )

    return [
        server.strip()
        for server in raw_servers.split(",")
        if server.strip()
    ]


## @var KAFKA_BOOTSTRAP_SERVERS
## Kafka broker addresses used by the incident producer and consumer.
KAFKA_BOOTSTRAP_SERVERS = _get_bootstrap_servers()

## @var KAFKA_TOPIC
## Kafka topic carrying persisted incident events.
KAFKA_TOPIC = os.getenv(
    "KAFKA_TOPIC",
    "incident-events",
)

## @var KAFKA_CONSUMER_GROUP
## Consumer group used by the real-time incident event consumer.
KAFKA_CONSUMER_GROUP = os.getenv(
    "KAFKA_CONSUMER_GROUP",
    "incident-realtime",
)
