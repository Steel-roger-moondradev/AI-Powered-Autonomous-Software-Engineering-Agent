from fastapi import FastAPI

app = FastAPI(
    title="PatchPilot API",
    description="AI-powered autonomous software engineering agent",
    version="0.1.0",
)


@app.get("/")
def root():
    return {
        "message": "PatchPilot API is running",
        "docs": "/docs",
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "app": "PatchPilot",
        "environment": "development",
    }