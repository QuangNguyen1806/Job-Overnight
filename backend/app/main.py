from fastapi import FastAPI

from app.routers import checkin_routes

app = FastAPI(title="Job Overnight")
app.include_router(checkin_routes.router)
from app.routers import company_routes
from app.routers import evaluation_routes

app = FastAPI(title="Job Overnight")
app.include_router(checkin_routes.router)

app.include_router(company_routes.router)
app.include_router(evaluation_routes.router)
