import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from app.services.mongo import mongo


async def main():
    await mongo.initialize()
    print(f"MongoDB ready: {mongo.db.name}")
    print("Collections are ready. You can open MongoDB Compass and refresh.")
    await mongo.close()


if __name__ == "__main__":
    asyncio.run(main())
