# TripGenie AI — Budget-aware travel planner

TripGenie AI is a React + Vite frontend backed by a FastAPI service. Gemini is the primary itinerary provider and Groq is the fallback provider.

## What is included

- Interactive trip form with destination, optional starting city, dates, group budget, travellers, travel style, interests and special requirements.
- Live per-traveller/per-day budget preview while entering the trip details.
- A small absolute sanity guard blocks only extremely low totals that cannot reasonably cover basic essentials. It is not a style-based recommended budget.
- AI budget assessment classifies a request as **comfortable**, **tight**, or **unworkable** using the destination, dates, group size, travel style and submitted total.
- If the budget is tight but workable, the AI is instructed to adapt the itinerary to the submitted total using practical low-cost choices.
- If no credible plan fits, the app shows a warning, a flexible recommended budget range, adjustment ideas and (when useful) a shorter-trip suggestion. It does not silently change the requested dates.
- An estimate above the user's budget is never presented as an affordable itinerary.
- Interactive day tabs, previous/next day controls, map search links, browser-local save and complete print/PDF export.
- Responsive styling and accessible status messaging.

## Important budget behavior

The budget is the **total for the whole group**, not per traveller. The backend performs a basic sanity check before calling an AI provider. The AI then makes the destination-specific feasibility assessment. There is no fixed minimum amount per travel style.

The model's assessment and cost figures are planning estimates, not verified quotes. The current form does not require a starting city; when it is left blank, intercity travel to and from the destination is excluded from the estimate. Add a starting city to let the AI consider it, but still verify transport costs independently.

The AI may still make mistakes. Always verify accommodation, transport, attraction charges, opening hours and local conditions before making bookings.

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
│   ├── .env.example
│   ├── package.json
│   └── vite.config.js
├── run.py
└── README.md
```

## 1. Keep your existing API keys safe

The ZIP intentionally does **not** contain `backend/.env`. Keep your existing `backend/.env` file. If you are setting up a fresh copy, create it from `backend/.env.example` and add your own provider keys privately.

Example:

```env
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-3.8-flash

GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL=openai/gpt-oss-120b
```

Gemini is attempted first. Groq is used if Gemini is unavailable or returns an invalid result. At least one provider key is required. Never put API keys in frontend files, screenshots, GitHub commits or public ZIPs.

## 2. Install backend dependencies

From the project root in PowerShell:

```powershell
py -m venv venv
.\\venv\\Scripts\\python.exe -m pip install -r backend\\requirements.txt
```

If your current virtual environment already works, you can keep it and install the updated requirements:

```powershell
.\\venv\\Scripts\\python.exe -m pip install -r backend\\requirements.txt
```

## 3. Start the backend

From the project root:

```powershell
.\\venv\\Scripts\\python.exe run.py
```

- API: `http://127.0.0.1:8000`
- Health check: `http://127.0.0.1:8000/health`
- Interactive API docs: `http://127.0.0.1:8000/docs`

## 4. Start the frontend

Open a second terminal:

```powershell
cd frontend
npm.cmd install
npm.cmd run dev
```

Open the local Vite address printed in the terminal, usually `http://localhost:5173`.

## 5. Use TripGenie

1. Enter the destination and (optionally) the starting city.
2. Select the trip dates and number of travellers.
3. Enter the **total group budget**.
4. Select a travel style and at least one interest.
5. Generate the assessment and itinerary.
6. If the budget is too tight, read the suggested range and practical adjustments. The app will not silently change your dates.
7. Use the day tabs, map links, Save trip or PDF export.

## Validation and limitations

- Past start dates are rejected.
- End dates before start dates are rejected.
- Trips are limited to 21 calendar days inclusive.
- The minimum sanity check is `₹250 × travellers × days + ₹300`. This is only an extreme-low-budget guard, not a suggested amount or a style-based minimum.
- A budget above the sanity floor is not automatically accepted: the AI must assess destination-specific feasibility.
- The Google Maps panel is a destination search, not live routing, traffic or verified activity markers.
- Save trip stores one trip in the current browser's local storage; it is not cloud/database storage.
- PDF export uses the browser's print dialog and a print-only report containing all itinerary days.
- Supabase variables are retained as placeholders but Supabase is not integrated in this version.

## Deployment note

For a deployed frontend, create `frontend/.env` with `VITE_API_URL` set to the backend URL. Update the backend CORS allow-list for your actual frontend domain before deployment. Never expose provider keys through `VITE_` variables.
