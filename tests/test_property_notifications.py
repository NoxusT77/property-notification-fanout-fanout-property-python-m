from unittest.mock import Mock

from src.infrai_client import InfraiClient
from src.property_notifications import PropertyEvent, fanout, notification_payload


def test_payload_preserves_event_identity_and_subscriber():
    event = PropertyEvent("inspection-22", "building-7", "inspection_reminder", "Annual inspection", "2026-10-01")
    payload = notification_payload(event, "tenant-alex")
    assert payload["event"]["event_id"] == "inspection-22"
    assert payload["event"]["kind"] == "inspection_reminder"
    assert payload["subscriber_id"] == "tenant-alex"


def test_fanout_supplies_required_queue_and_payload(monkeypatch):
    monkeypatch.setenv("INFRAI_API_KEY", "test-key")
    client = InfraiClient()
    client._request = Mock(return_value={"message_id": "test-message"})
    event = PropertyEvent("inspection-22", "building-7", "inspection_reminder", "Annual inspection", "2026-10-01")

    result = fanout(event, ["test-subscriber"], client, "staging-queue")

    client._request.assert_called_once_with(
        "POST", "/v1/queue/publish",
        {"queue": "staging-queue", "payload": notification_payload(event, "test-subscriber")},
    )
    assert result == [{"message_id": "test-message"}]
