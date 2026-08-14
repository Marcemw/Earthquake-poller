import asyncio
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Query
from app.database import init_db, get_top_earthquakes
from app.poller import poll_earthquakes

logger = logging.getLogger("earthquake_poller")

POLL_INTERVAL_SECONDS = 300  # Poll every 5 minutes


async def background_poller():
    """
    Infinite loop running in the background.
    Executes the polling logic periodically without blocking HTTP requests.
    """
    while True:
        try:
            # Run the synchronous poller function in a thread pool to avoid blocking the async event loop
            await asyncio.to_thread(poll_earthquakes)
        except Exception as err:
            logger.error(f"Unexpected error in background poller loop: {err}")

        # Wait for the next interval
        await asyncio.sleep(POLL_INTERVAL_SECONDS)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    FastAPI Lifespan Context Manager.
    Handles startup and shutdown logic for the application.
    """
    # --- STARTUP LOGIC ---
    logger.info("Initializing database...")
    init_db()

    logger.info("Running initial earthquake poll...")
    # Execute an immediate initial poll so the database has data right on startup
    await asyncio.to_thread(poll_earthquakes)

    logger.info("Starting background poller task...")
    poller_task = asyncio.create_task(background_poller())

    yield  # The app is running and serving requests here

    # --- SHUTDOWN LOGIC ---
    logger.info("Stopping background poller task...")
    poller_task.cancel()


app = FastAPI(
    title="Earthquake Poller API",
    description="A service that periodically polls USGS earthquake data, stores it resiliently, and exposes top events.",
    version="1.0",
    lifespan=lifespan
)


@app.get("/")
def read_root():
    """Health check endpoint."""
    return {
        "status": "online",
        "service": "Earthquake Poller",
        "docs": "/docs"
    }


@app.get("/earthquakes/top")
def get_top_events(
        limit: int = Query(default=10, ge=1, le=100, description="Number of top magnitude earthquakes to return")):
    """
    Returns the earthquakes with the highest magnitude stored in the database.
    """
    earthquakes = get_top_earthquakes(limit=limit)
    return {
        "count": len(earthquakes),
        "earthquakes": earthquakes
    }
