from fastapi import FastAPI

from app.routers import checkin_routes

app = FastAPI(title="Job Overnight")
app.include_router(checkin_routes.router)
