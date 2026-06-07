"""Create an API key for an existing workspace.

Usage:
    python -m scripts.create_api_key <workspace_slug> <key_name>
"""

import asyncio
import sys

from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.config import settings
from app.core.security import generate_api_key, key_prefix
from app.models.workspace import APIKey, Workspace


async def _create(slug: str, key_name: str) -> None:
    engine = create_async_engine(settings.database_url)
    factory = async_sessionmaker(engine, expire_on_commit=False)

    async with factory() as db:
        result = await db.execute(select(Workspace).where(Workspace.slug == slug))
        workspace = result.scalar_one_or_none()
        if workspace is None:
            print(f"Error: workspace with slug '{slug}' not found.")
            await engine.dispose()
            sys.exit(1)

        raw_key, key_hash = generate_api_key()
        api_key = APIKey(
            workspace_id=workspace.id,
            name=key_name,
            key_hash=key_hash,
            key_prefix=key_prefix(raw_key),
        )
        db.add(api_key)
        await db.commit()

    print(f"Workspace : {workspace.name} ({slug})")
    print(f"Key name  : {key_name}")
    print(f"API key   : {raw_key}")
    print("(Store this key — it will not be shown again.)")
    await engine.dispose()


def main() -> None:
    if len(sys.argv) != 3:
        print("Usage: python -m scripts.create_api_key <workspace_slug> <key_name>")
        sys.exit(1)
    asyncio.run(_create(sys.argv[1], sys.argv[2]))


if __name__ == "__main__":
    main()

