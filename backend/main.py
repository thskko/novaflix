from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="NOVAFLIX API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def home():
    return {
        "app": "NOVAFLIX",
        "status": "running",
        "version": "2.0"
    }

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/api/features")
def features():
    return {
        "features": [
            "movie_upload",
            "scene_analysis",
            "recap_script",
            "voice_over",
            "subtitles",
            "video_render"
        ]
    }
