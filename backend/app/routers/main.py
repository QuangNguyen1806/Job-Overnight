import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routers.resume_routes import router as resume_router
from app.routers.checkin_routes import router as checkin_router

app = FastAPI(title="Job-Overnight API", version="0.1.0")
app.add_middleware(CORSMiddleware, allow_origins=os.getenv("CORS_ORIGINS", "http://localhost:3000,http://localhost:5173").split(","), allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
app.include_router(resume_router)
app.include_router(checkin_router)
# Other teams can opt in to their routers once ready.
if os.getenv("ENABLE_APPLICATION_ROUTES") == "1":
    from app.routers.application_routes import router as application_router
    app.include_router(application_router)

@app.get("/health")
def health_check():
    return {"status": "healthy"}
