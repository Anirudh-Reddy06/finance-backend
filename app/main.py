from fastapi import FastAPI
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware

from app.api import dashboard, records
from app.core.rate_limit import limiter
from app.api.auth import router as auth_router
from app.api.users import router as users_router
from app.database import Base, engine
from app.models.record import Record
from app.models.user import User

Base.metadata.create_all(bind=engine)

app = FastAPI()
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_middleware(SlowAPIMiddleware)

app.include_router(auth_router)
app.include_router(users_router)
app.include_router(records.router)
app.include_router(dashboard.router)


@app.get("/")
def read_root():
    return {"message": "Finance Backend API is running"}
