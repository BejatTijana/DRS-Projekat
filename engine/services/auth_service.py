import time

from flask import current_app


MAX_LOGIN_ATTEMPTS = 3
LOCKOUT_SECONDS = 15 * 60


def get_redis():
    return current_app.extensions["redis_client"]


# Login attempts

def login_attempts_key(email):
    return f"auth:attempts:{email.strip().lower()}"


def is_account_locked(email):
    redis_client = get_redis()

    attempts = redis_client.get(
        login_attempts_key(email)
    )

    return int(attempts or 0) >= MAX_LOGIN_ATTEMPTS


def register_failed_attempt(email):
    redis_client = get_redis()
    key = login_attempts_key(email)

    script = """
    local attempts = tonumber(redis.call('GET', KEYS[1]) or '0')
    local maximum = tonumber(ARGV[1])
    local duration = tonumber(ARGV[2])

    if attempts >= maximum then
        return attempts
    end

    attempts = redis.call('INCR', KEYS[1])

    if attempts == 1 or attempts == maximum then
        redis.call('EXPIRE', KEYS[1], duration)
    end

    return attempts
    """

    return redis_client.eval(
        script,
        1,
        key,
        MAX_LOGIN_ATTEMPTS,
        LOCKOUT_SECONDS
    )


def clear_failed_attempts(email):
    redis_client = get_redis()

    redis_client.delete(
        login_attempts_key(email)
    )


def get_lockout_remaining(email):
    redis_client = get_redis()

    return max(
        redis_client.ttl(login_attempts_key(email)),
        0
    )


# JWT blacklist

def blacklist_key(jti):
    return f"auth:blacklist:{jti}"


def revoke_token(jti, expires_at):
    redis_client = get_redis()

    remaining_time = max(
        int(expires_at - time.time()) + 1,
        1
    )

    redis_client.set(
        blacklist_key(jti),
        "1",
        ex=remaining_time
    )


def is_token_revoked(jti):
    redis_client = get_redis()

    return bool(
        redis_client.exists(blacklist_key(jti))
    )