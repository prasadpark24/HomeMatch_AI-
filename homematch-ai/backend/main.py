"""
main.py — FastAPI application entrypoint.
Run with: uvicorn main:app --reload --port 8000
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from routers import auth, properties, finance, recommendations, chatbot

app = FastAPI(
    title="HomeMatch AI",
    description="Broker-free house search platform with AI-driven recommendations",
    version="1.0.0",
)

# Allow the React dev server (port 5173) to call our API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register all routers
app.include_router(auth.router)
app.include_router(properties.router)
app.include_router(finance.router)
app.include_router(recommendations.router)
app.include_router(chatbot.router)


@app.get("/", tags=["Health"])
def root():
    return {"status": "ok", "message": "HomeMatch AI API is running"}


@app.get("/health", tags=["Health"])
def health():
    return {"status": "healthy"}
