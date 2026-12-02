"""QuikTrip application startup and shared API error handling."""
from contextlib import asynccontextmanager
import logging
import sqlite3
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from . import models, local_hotels
from .controllers import router


@asynccontextmanager
async def lifespan(app):
    models.initialize()
    local_hotels.initialize()
    yield


app = FastAPI(title='QuikTrip API', lifespan=lifespan)
app.include_router(router)


@app.exception_handler(LookupError)
async def missing_record(request: Request, error: LookupError):
    return JSONResponse(status_code=404, content={'detail': str(error)})


@app.exception_handler(sqlite3.Error)
async def database_error(request: Request, error: sqlite3.Error):
    logging.getLogger(__name__).error('Database operation failed', exc_info=error)
    return JSONResponse(status_code=503, content={'detail': 'Database unavailable. Please try again.'})
