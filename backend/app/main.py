# =========================================================
# TRIPGENIE AI — FASTAPI APPLICATION
# =========================================================

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import ValidationError

from app.ai_service import generate_itinerary
from app.schemas import TravelRequest

app = FastAPI(
    title="TripGenie AI",
    description="AI-powered personalized travel itinerary planner",
    version="1.1.0",
)

# Permit the local Vite development server to call this API.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "https://tripgenie-ai-vert.vercel.app", "https://tripgenie-lj83s5xqb-dev-vishal-04.vercel.app"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def home():
    return {"message": "Welcome to TripGenie AI", "status": "running"}


@app.get("/health")
def health_check():
    return {"status": "healthy", "application": "TripGenie AI"}


@app.post("/generate-itinerary")
def create_itinerary(request: TravelRequest):
    try:
        itinerary = generate_itinerary(request)
        return {"status": "success", "itinerary": itinerary}
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except Exception as error:
        # Keep technical details in the server terminal, not in the user UI.
        print(f"TripGenie generation error: {type(error).__name__}: {error}")
        raise HTTPException(
            status_code=500,
            detail="We couldn't generate your itinerary right now. Please try again.",
        ) from error
