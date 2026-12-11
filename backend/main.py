from fastapi import FastAPI

app = FastAPI(title="NOVAFLIX API")

@app.get("/")
def home():
    return {"app": "NOVAFLIX", "status": "running"}

@app.get("/health")
def health():
    return {"status": "ok"}
