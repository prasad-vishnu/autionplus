"""
FastAPI application entry point.
Run with: uvicorn backend.main:app --reload --port 8000
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.database import init_db
from backend.routes.auth_routes import router as auth_router
from backend.routes.settings_routes import router as settings_router
from backend.routes.dashboard_routes import router as dashboard_router

app = FastAPI(
    title="Auction+ API",
    description="Cricket Player Auction Portal — backend API",
    version="1.0.0",
)

# Allow the Flask frontend (running on a different port) to call the API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5000", "http://127.0.0.1:5000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register route groups
app.include_router(auth_router)
app.include_router(settings_router)
app.include_router(dashboard_router)


@app.on_event("startup")
def startup_event():
    """Initialize the database schema and seed default data on first run."""
    init_db()


@app.get("/health", tags=["health"])
def health_check():
    return {"status": "ok"}
