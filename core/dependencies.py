from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import AsyncSession
from db.relational_db import AsyncSessionLocal
from db.cache import redis_client

async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """Dependency for providing an async database session."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()

async def get_redis():
    """Dependency for providing a redis connection."""
    yield redis_client
