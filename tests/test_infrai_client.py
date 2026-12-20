from unittest.mock import Mock

import pytest

from src.infrai_client import InfraiClient, InfraiError


@pytest.mark.parametrize("retry_after, delay", [("0.25", 0.25), (None, 1)])
def test_429_error_envelope_retries(monkeypatch, retry_after, delay):
    monkeypatch.setenv("INFRAI_API_KEY", "test-key")
    rejected = Mock(status_code=429, headers={"Retry-After": retry_after})
    rejected.json.return_value = {"ok": False, "error": {"code": "RATE_LIMITED"}}
    accepted = Mock(status_code=200)
    accepted.json.return_value = {"ok": True, "data": {"message_id": "test"}}
    request = Mock(side_effect=[rejected, accepted])
    sleep = Mock()
    monkeypatch.setattr("src.infrai_client.requests.request", request)
    monkeypatch.setattr("src.infrai_client.time.sleep", sleep)

    assert InfraiClient().publish("test-queue", {}) == {"message_id": "test"}
    assert request.call_count == 2
    sleep.assert_called_once_with(delay)


@pytest.mark.parametrize("status, attempts, delays", [(429, 4, [1, 2, 4]), (400, 1, [])])
def test_rejected_request_preserves_error(monkeypatch, status, attempts, delays):
    monkeypatch.setenv("INFRAI_API_KEY", "test-key")
    error = {"code": "REJECTED", "message": "request rejected"}
    response = Mock(status_code=status, headers={})
    response.json.return_value = {"ok": False, "error": error}
    request = Mock(return_value=response)
    sleep = Mock()
    monkeypatch.setattr("src.infrai_client.requests.request", request)
    monkeypatch.setattr("src.infrai_client.time.sleep", sleep)

    with pytest.raises(InfraiError) as raised:
        InfraiClient().publish("test-queue", {})
    assert (raised.value.code, raised.value.detail, raised.value.status) == ("REJECTED", error, status)
    assert request.call_count == attempts
    assert [call.args[0] for call in sleep.call_args_list] == delays
