import redis.asyncio as redis
from core.config import settings

# Initialize Redis client
# TODO: Ensure proper connection pooling and error handling for production
redis_client = redis.from_url(settings.REDIS_URL, decode_responses=True)
