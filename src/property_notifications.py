"""Fan out property-management events through an Infrai queue."""
from dataclasses import asdict, dataclass
from typing import Literal

from .infrai_client import InfraiClient


@dataclass(frozen=True)
class PropertyEvent:
    event_id: str
    property_id: str
    kind: Literal["maintenance_request", "tenant_document", "inspection_reminder"]
    subject: str
    details: str


def notification_payload(event: PropertyEvent, subscriber_id: str) -> dict:
    return {"event": asdict(event), "subscriber_id": subscriber_id}


def fanout(event: PropertyEvent, subscriber_ids: list[str], client: InfraiClient, queue: str) -> list[dict]:
    """Publish one message per subscriber; event_id keeps retries idempotent for consumers."""
    return [client.publish(queue, notification_payload(event, subscriber_id)) for subscriber_id in subscriber_ids]


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--queue", required=True, help="Existing Infrai queue name")
    args = parser.parse_args()
    event = PropertyEvent("maint-104", "building-7", "maintenance_request", "Leaking tap", "Kitchen tap needs repair")
    result = fanout(event, ["tenant-alex", "manager-lee"], InfraiClient(), args.queue)
    print(f"queued {len(result)} property notifications for {event.event_id}")
