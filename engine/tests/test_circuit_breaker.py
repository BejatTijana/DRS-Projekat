import time
import uuid

from concurrent.futures import ThreadPoolExecutor

import pytest

from app import app
from services import circuit_breaker as cb


@pytest.fixture
def circuit_context(monkeypatch):
    prefix = f"test:circuit:{uuid.uuid4().hex}:"

    monkeypatch.setattr(
        cb, "STATE_KEY", prefix + "state"
    )

    monkeypatch.setattr(
        cb, "FAILURES_KEY", prefix + "failures"
    )

    monkeypatch.setattr(
        cb, "PROBE_KEY", prefix + "probe"
    )

    monkeypatch.setitem(
        app.config, "WEATHER_FAILURE_THRESHOLD", 5
    )

    monkeypatch.setitem(
        app.config, "WEATHER_RECOVERY_TIMEOUT", 60
    )

    with app.app_context():
        redis_client = cb.get_redis()

        try:
            yield redis_client

        finally:
            keys = list(
                redis_client.scan_iter(f"{prefix}*")
            )

            if keys:
                redis_client.delete(*keys)


def open_circuit():
    for _ in range(5):
        cb.record_failure()


def half_open_circuit(redis_client):
    open_circuit()

    redis_client.delete(
        cb.STATE_KEY + ":cooldown"
    )

    cb.refresh_state()


def failing_api():
    raise TimeoutError("Weather API timeout.")


def test_initial_state(circuit_context):
    assert cb.get_state() == "CLOSED"


def test_initial_failure_count(circuit_context):
    assert cb.get_failure_count() == 0


def test_closed_allows_request(circuit_context):
    assert cb.before_request() is None


def test_first_failure(circuit_context):
    cb.record_failure()

    assert cb.get_failure_count() == 1
    assert cb.get_state() == "CLOSED"


def test_four_failures(circuit_context):
    for _ in range(4):
        cb.record_failure()

    assert cb.get_failure_count() == 4
    assert cb.get_state() == "CLOSED"


def test_five_failures_open_circuit(circuit_context):
    open_circuit()

    assert cb.get_state() == "OPEN"
    assert cb.get_failure_count() == 5


def test_open_blocks_requests(circuit_context):
    open_circuit()

    with pytest.raises(cb.CircuitOpenError):
        cb.before_request()


def test_cooldown_ttl(circuit_context):
    open_circuit()

    ttl = circuit_context.ttl(
        cb.STATE_KEY + ":cooldown"
    )

    assert 0 < ttl <= 60


def test_stays_open_during_cooldown(circuit_context):
    open_circuit()

    assert cb.refresh_state() == "OPEN"


def test_half_open_after_cooldown(circuit_context):
    half_open_circuit(circuit_context)

    assert cb.get_state() == "HALF_OPEN"


def test_half_open_allows_probe(circuit_context):
    half_open_circuit(circuit_context)

    token = cb.before_request()

    assert isinstance(token, str)
    assert len(token) > 0


def test_second_probe_blocked(circuit_context):
    half_open_circuit(circuit_context)

    cb.before_request()

    with pytest.raises(cb.CircuitOpenError):
        cb.before_request()


def test_successful_probe_closes_circuit(circuit_context):
    half_open_circuit(circuit_context)

    token = cb.before_request()

    cb.record_success(token)

    assert cb.get_state() == "CLOSED"
    assert cb.get_failure_count() == 0


def test_failed_probe_reopens_circuit(circuit_context):
    half_open_circuit(circuit_context)

    token = cb.before_request()

    cb.record_failure(token)

    assert cb.get_state() == "OPEN"
    assert cb.get_failure_count() == 5

    assert circuit_context.ttl(
        cb.STATE_KEY + ":cooldown"
    ) > 0


def test_success_resets_failures(circuit_context):
    cb.record_failure()
    cb.record_failure()

    cb.record_success()

    assert cb.get_failure_count() == 0


def test_invalid_probe_token(circuit_context):
    half_open_circuit(circuit_context)

    cb.before_request()

    cb.record_success("invalid-token")

    assert cb.get_state() == "HALF_OPEN"


def test_invalid_failure_token(circuit_context):
    half_open_circuit(circuit_context)

    cb.before_request()

    cb.record_failure("invalid-token")

    assert cb.get_state() == "HALF_OPEN"


def test_expired_probe_can_be_replaced(circuit_context):
    half_open_circuit(circuit_context)

    first_token = cb.before_request()

    circuit_context.delete(cb.PROBE_KEY)

    second_token = cb.before_request()

    assert first_token != second_token


def test_old_probe_cannot_close_circuit(circuit_context):
    half_open_circuit(circuit_context)

    first_token = cb.before_request()

    circuit_context.delete(cb.PROBE_KEY)

    second_token = cb.before_request()

    cb.record_success(first_token)

    assert cb.get_state() == "HALF_OPEN"

    cb.record_success(second_token)

    assert cb.get_state() == "CLOSED"


def test_success_while_open_is_ignored(circuit_context):
    open_circuit()

    cb.record_success()

    assert cb.get_state() == "OPEN"


def test_failure_while_open_is_ignored(circuit_context):
    open_circuit()

    cb.record_failure()

    assert cb.get_failure_count() == 5


def test_wrapper_returns_result(circuit_context):
    result = cb.call_with_circuit_breaker(
        lambda: {"temperature": 15}
    )

    assert result == {"temperature": 15}


def test_wrapper_counts_timeout(circuit_context):
    with pytest.raises(TimeoutError):
        cb.call_with_circuit_breaker(failing_api)

    assert cb.get_failure_count() == 1


def test_wrapper_opens_after_five_timeouts(circuit_context):
    for _ in range(5):
        with pytest.raises(TimeoutError):
            cb.call_with_circuit_breaker(failing_api)

    assert cb.get_state() == "OPEN"


def test_wrapper_does_not_call_open_api(circuit_context):
    open_circuit()

    calls = []

    def weather_api():
        calls.append(1)

    with pytest.raises(cb.CircuitOpenError):
        cb.call_with_circuit_breaker(weather_api)

    assert calls == []


def test_wrapper_recovers_after_cooldown(circuit_context):
    half_open_circuit(circuit_context)

    result = cb.call_with_circuit_breaker(
        lambda: {"temperature": 20}
    )

    assert result == {"temperature": 20}
    assert cb.get_state() == "CLOSED"


def test_wrapper_failed_recovery(circuit_context):
    half_open_circuit(circuit_context)

    with pytest.raises(TimeoutError):
        cb.call_with_circuit_breaker(failing_api)

    assert cb.get_state() == "OPEN"


def test_concurrent_failures(circuit_context):
    def register_failure():
        with app.app_context():
            cb.record_failure()

    with ThreadPoolExecutor(max_workers=10) as executor:
        list(executor.map(
            lambda _: register_failure(),
            range(10)
        ))

    assert cb.get_state() == "OPEN"
    assert cb.get_failure_count() == 5


def test_concurrent_probes(circuit_context):
    half_open_circuit(circuit_context)

    def attempt_probe():
        with app.app_context():
            try:
                cb.before_request()
                return True

            except cb.CircuitOpenError:
                return False

    with ThreadPoolExecutor(max_workers=10) as executor:
        results = list(executor.map(
            lambda _: attempt_probe(),
            range(10)
        ))

    assert results.count(True) == 1
    assert results.count(False) == 9


def test_real_cooldown_expiration(
    circuit_context, monkeypatch
):
    monkeypatch.setitem(
        app.config,
        "WEATHER_RECOVERY_TIMEOUT",
        1
    )

    open_circuit()

    deadline = time.monotonic() + 3

    while time.monotonic() < deadline:
        if cb.refresh_state() == "HALF_OPEN":
            break

        time.sleep(0.05)

    assert cb.get_state() == "HALF_OPEN"