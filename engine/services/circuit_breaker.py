import uuid

from flask import current_app


STATE_KEY = "weather:circuit:state"
FAILURES_KEY = "weather:circuit:failures"
PROBE_KEY = "weather:circuit:probe"


class CircuitOpenError(Exception):
    pass


def get_redis():
    return current_app.extensions["redis_client"]


def get_state():
    redis_client = get_redis()

    return redis_client.get(STATE_KEY) or "CLOSED"


def get_failure_count():
    redis_client = get_redis()

    return int(redis_client.get(FAILURES_KEY) or 0)


def before_request():
    redis_client = get_redis()

    token = uuid.uuid4().hex

    probe_timeout = (
        current_app.config["WEATHER_API_TIMEOUT"] + 10
    )

    script = """
    local state = redis.call('GET', KEYS[1]) or 'CLOSED'

    if state == 'OPEN' then
        return 'BLOCKED'
    end

    if state == 'CLOSED' then
        return 'CLOSED'
    end

    local acquired = redis.call(
        'SET', KEYS[2], ARGV[1],
        'NX', 'EX', ARGV[2]
    )

    if acquired then
        return 'PROBE'
    end

    return 'BLOCKED'
    """

    result = redis_client.eval(
        script,
        2,
        STATE_KEY,
        PROBE_KEY,
        token,
        probe_timeout
    )

    if result == "BLOCKED":
        raise CircuitOpenError(
            "Weather API is temporarily unavailable."
        )

    if result == "PROBE":
        return token

    return None


def record_success(probe_token=None):
    redis_client = get_redis()

    script = """
    local state = redis.call('GET', KEYS[1]) or 'CLOSED'

    if ARGV[1] ~= '' then
        local owner = redis.call('GET', KEYS[3])

        if state ~= 'HALF_OPEN' or owner ~= ARGV[1] then
            return 0
        end
    elseif state ~= 'CLOSED' then
        return 0
    end

    redis.call('SET', KEYS[1], 'CLOSED')
    redis.call('DEL', KEYS[2], KEYS[3])

    return 1
    """

    redis_client.eval(
        script,
        3,
        STATE_KEY,
        FAILURES_KEY,
        PROBE_KEY,
        probe_token or ""
    )


def record_failure(probe_token=None):
    redis_client = get_redis()

    threshold = current_app.config[
        "WEATHER_FAILURE_THRESHOLD"
    ]

    recovery_timeout = current_app.config[
        "WEATHER_RECOVERY_TIMEOUT"
    ]

    script = """
    local state = redis.call('GET', KEYS[1]) or 'CLOSED'

    if ARGV[1] ~= '' then
        local owner = redis.call('GET', KEYS[3])

        if state ~= 'HALF_OPEN' or owner ~= ARGV[1] then
            return 0
        end

        redis.call('SET', KEYS[2], ARGV[2])
    elseif state == 'CLOSED' then
        local failures = redis.call('INCR', KEYS[2])

        if failures < tonumber(ARGV[2]) then
            return failures
        end
    else
        return 0
    end

    redis.call('SET', KEYS[1], 'OPEN')
    redis.call('SET', KEYS[4], '1', 'EX', ARGV[3])
    redis.call('DEL', KEYS[3])

    return tonumber(ARGV[2])
    """

    redis_client.eval(
        script,
        4,
        STATE_KEY,
        FAILURES_KEY,
        PROBE_KEY,
        STATE_KEY + ":cooldown",
        probe_token or "",
        threshold,
        recovery_timeout
    )


def refresh_state():
    redis_client = get_redis()

    script = """
    local state = redis.call('GET', KEYS[1]) or 'CLOSED'

    if state == 'OPEN' then
        if redis.call('EXISTS', KEYS[2]) == 0 then
            redis.call('SET', KEYS[1], 'HALF_OPEN')
            return 'HALF_OPEN'
        end
    end

    return state
    """

    return redis_client.eval(
        script,
        2,
        STATE_KEY,
        STATE_KEY + ":cooldown"
    )


def call_with_circuit_breaker(function, *args, **kwargs):
    refresh_state()

    probe_token = before_request()

    try:
        result = function(*args, **kwargs)

    except Exception:
        record_failure(probe_token)
        raise

    record_success(probe_token)

    return result