from unittest.mock import patch

from app.cache.cache import RedisCache


def test_redis_cache_creates_connection_with_valid_options():
    with patch("redis.Redis.ping", return_value=True):
        cache = RedisCache("redis://localhost:6379/0")

    connection = cache.client.connection_pool.make_connection()
    assert connection.socket_connect_timeout == 0.5
