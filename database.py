import os
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import DeclarativeBase

# Simple local .env file parser to load configuration without extra dependencies
if os.path.exists(".env"):
    with open(".env", "r") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, val = line.split("=", 1)
                os.environ[key.strip()] = val.strip()

# Retrieve database URL from environments, defaulting to SQLite
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./library.db")

# Normalize database URLs for async engines
if DATABASE_URL.startswith("postgresql://"):
    # Convert traditional postgresql:// to async-compatible postgresql+asyncpg://
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+asyncpg://", 1)
elif DATABASE_URL.startswith("sqlite://") and not DATABASE_URL.startswith("sqlite+aiosqlite://"):
    # Convert traditional sqlite:// to async-compatible sqlite+aiosqlite://
    DATABASE_URL = DATABASE_URL.replace("sqlite://", "sqlite+aiosqlite://", 1)

# Engine connection arguments
connect_args = {}
if "sqlite" in DATABASE_URL:
    # SQLite requires check_same_thread=False when accessed across multiple threads
    connect_args["check_same_thread"] = False

# Create the asynchronous SQLAlchemy engine
engine = create_async_engine(
    DATABASE_URL,
    connect_args=connect_args,
    echo=False  # Set to True for database query logs in console
)

# Create SessionMaker for yielding async DB sessions
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False
)

# Declarative base class for models (SQLAlchemy 2.0 style)
class Base(DeclarativeBase):
    pass

# Dependency injection for database sessions
async def get_db():
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
