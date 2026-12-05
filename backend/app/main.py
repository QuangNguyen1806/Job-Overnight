from fastapi import FastAPI

from app.routers import checkin_routes
from app.routers import resume_routes

app = FastAPI(title="Job Overnight")
app.include_router(checkin_routes.router)
app.include_router(resume_routes.router)