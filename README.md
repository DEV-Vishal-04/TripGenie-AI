# TripGenie AI

TripGenie AI is a React + Vite travel-planning interface backed by a FastAPI service and Groq-powered itinerary generation.

## Features in this project

- Travel request form with destination, dates, budget, travellers, interests, travel style, and optional requirements.
- Frontend and backend date validation (past start dates rejected; end date cannot precede start date).
- Groq-generated itinerary with one day for every requested calendar date, inclusive.
- Backend response normalization so a missing model day does not silently disappear. A missing day is clearly marked as a flexible exploration day rather than fabricated with named attractions.
- Interactive day-by-day itinerary view and destination map search.
- Browser-local trip save (`localStorage`); this is not cloud persistence.
- Full itinerary PDF export using the browser's Print → Save as PDF flow. The PDF layout includes every itinerary day, not just the currently selected day.
- INR cost estimates. These are AI estimates, not verified live prices.

## Project structure

```text
TripGenie-AI/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── ai_service.py
│   │   ├── config.py
│   │   ├── main.py
│   │   └── schemas.py
│   ├── .env.example
│   └── requirements.txt
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── assets/
│   │   ├── App.jsx
│   │   ├── App.css
│   │   ├── index.css
│   │   └── main.jsx
│   ├── package.json
│   └── vite.config.js
├── run.py
└── README.md
```

## 1. Configure the Groq API key

Create `backend/.env` using `backend/.env.example` as a guide:

```env
GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL=openai/gpt-oss-120b
```

Keep the real `.env` private. Do not commit or share it.

## 2. Install backend dependencies

From the project root in PowerShell:

```powershell
py -m venv venv
.\venv\Scripts\python.exe -m pip install -r backend\requirements.txt
```

If your existing `venv` already works, you do not need to recreate it.

## 3. Start the backend

From the project root:

```powershell
.\venv\Scripts\python.exe run.py
```

Backend health check: `http://127.0.0.1:8000/health`
API documentation: `http://127.0.0.1:8000/docs`

## 4. Install and start the frontend

Open a second terminal:

```powershell
cd frontend
npm.cmd install
npm.cmd run dev
```

Open the Vite URL shown in the terminal, usually `http://localhost:5173`.

## 5. Generate and export a trip

1. Enter a destination and select a start and end date.
2. Select at least one interest and complete the budget and traveller fields.
3. Generate the itinerary.
4. Use the day tabs to inspect each day in the web app.
5. Select **Save full itinerary PDF** and choose **Save as PDF** in the browser print dialog.

The PDF uses a separate print-only report that renders every returned day in sequence.

## Validation and limits

- Past start dates are rejected in both the browser and API.
- End dates before start dates are rejected.
- The current MVP limits a trip to 21 calendar days inclusive to keep AI generation manageable.
- The backend uses the exact requested date range to normalize the returned days. If the model omits a day, the app adds a transparent flexible placeholder for that date; it does not invent a specific attraction.
- Map display is a Google Maps destination search, not live routing, traffic, or a verified activity-marker map.
- `Save trip` stores one trip in the current browser's local storage. It does not use Supabase or cloud storage.
- Costs, attractions, and travel advice are AI-generated. Confirm prices, opening hours, accessibility, and travel conditions independently.

## Optional deployment API URL

For a deployed frontend, create `frontend/.env` with:

```env
VITE_API_URL=https://your-backend-domain.example
```

Configure the backend CORS allow-list for the actual deployed frontend origin before deployment. Never expose the Groq API key in frontend variables.
