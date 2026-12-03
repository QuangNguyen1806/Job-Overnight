from fastapi import FastAPI

from app.routers.resume_routes import router as resume_router
from app.routers.job_routes import router as job_router
from app.routers.application_routes import router as application_router
from app.routers.checkin_routes import router as checkin_router


app = FastAPI(
    title="Job-Overnight API",
    version="0.1.0"
)

app.include_router(resume_router)
app.include_router(job_router)
app.include_router(application_router)
app.include_router(checkin_router)


@app.get("/health")
def health_check():
    return {"status": "healthy"}