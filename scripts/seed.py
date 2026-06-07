"""Create a demo workspace and API key. Prints the raw key once."""

import asyncio

from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.config import settings
from app.core.security import generate_api_key, key_prefix
from app.models.workspace import APIKey, Workspace


async def _seed() -> None:
    engine = create_async_engine(settings.database_url)
    factory = async_sessionmaker(engine, expire_on_commit=False)

    async with factory() as db:
        result = await db.execute(select(Workspace).where(Workspace.slug == "demo"))
        existing = result.scalar_one_or_none()
        if existing is not None:
            print("Demo workspace already exists — skipping seed.")
            await engine.dispose()
            return

        workspace = Workspace(name="Demo Workspace", slug="demo")
        db.add(workspace)
        await db.flush()

        raw_key, key_hash = generate_api_key()
        api_key = APIKey(
            workspace_id=workspace.id,
            name="Default",
            key_hash=key_hash,
            key_prefix=key_prefix(raw_key),
        )
        db.add(api_key)
        await db.commit()

    print("Workspace slug : demo")
    print(f"API key        : {raw_key}")
    print("(Store this key — it will not be shown again.)")
    await engine.dispose()


def main() -> None:
    asyncio.run(_seed())


if __name__ == "__main__":
    main()

