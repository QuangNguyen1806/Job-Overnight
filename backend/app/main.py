import logging
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse

from app.middleware.request_timing import RequestTimingMiddleware

from app.routers.resume_routes import router as resume_router
from app.routers.checkin_routes import router as checkin_router
from app.routers.company_routes import router as company_router
from app.routers.evaluation_routes import router as evaluation_router
from app.routers.auth_routes import router as auth_router
from app.routers.criteria_routes import router as criteria_router
from app.routers.job_routes import router as job_router

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)

app = FastAPI(
    title="Job-Overnight API",
    version="0.1.0",
)

app.add_middleware(RequestTimingMiddleware)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        origin.strip()
        for origin in os.getenv(
            "CORS_ORIGINS",
            "http://localhost:3000,http://localhost:5173",
        ).split(",")
        if origin.strip()
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Register API routers
app.include_router(auth_router)
app.include_router(resume_router)
app.include_router(checkin_router)
app.include_router(company_router)
app.include_router(evaluation_router)
app.include_router(criteria_router)
app.include_router(job_router)

# Enable autofill routes when configured
if os.getenv("ENABLE_APPLICATION_ROUTES") == "1":
    from app.routers.application_routes import (
        router as application_router,
    )

    app.include_router(application_router)


@app.get("/", include_in_schema=False)
def root():
    # The API has no home page; send browsers to the interactive docs.
    return RedirectResponse(url="/docs")


@app.get("/health")
def health_check():
    return {"status": "healthy"}
