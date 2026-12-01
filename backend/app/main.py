import os
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from . import auth, models, schemas
from .database import Base, SessionLocal, engine, get_db
from .routers import admin, export, ingredients, stats, waste


def fill_empty_database():
    """On a fresh demo deployment (AUTO_SEED=1) the database starts empty, so fill it with demo data."""
    with SessionLocal() as db:
        is_empty = db.scalar(select(func.count(models.Restaurant.id))) == 0
    if is_empty:
        from seed_demo import generate  # lives next to the app folder in backend/

        generate()


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    if os.getenv("AUTO_SEED") == "1":
        fill_empty_database()
    yield


app = FastAPI(title="Waste Tracker API", lifespan=lifespan)

client_url = os.getenv("CLIENT_URL", "http://localhost:5173").rstrip("/")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[client_url],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Staff can enter waste without a login. Everything else needs the manager password.
protected = [Depends(auth.require_admin)]

app.include_router(auth.router)
app.include_router(waste.router)  # staff: enter waste, see entries
app.include_router(ingredients.router)  # staff: read the list. Add, edit and delete check the login inside
app.include_router(stats.router, dependencies=protected)  # dashboard: manager only
app.include_router(export.router, dependencies=protected)
app.include_router(admin.router, dependencies=protected)


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/restaurants", response_model=list[schemas.RestaurantOut])
def list_restaurants(db: Session = Depends(get_db)):
    return db.scalars(select(models.Restaurant).order_by(models.Restaurant.name)).all()