import asyncio
import os
import sys
from pathlib import Path

backend = Path(__file__).resolve().parents[1] / "backend"
sys.path.insert(0, str(backend))
os.chdir(backend)

from app.services.mongo import mongo


async def main():
    await mongo.initialize()
    print(f"MongoDB database ready: {mongo.db.name}")
    print("Collections and indexes created if they did not already exist.")
    print("Open MongoDB Compass -> mongodb://localhost:27017 -> refresh.")
    await mongo.close()


if __name__ == "__main__":
    asyncio.run(main())
