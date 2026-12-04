# =========================================================
# TRIPGENIE AI — GROQ ITINERARY SERVICE
# =========================================================

import json
from datetime import timedelta

from groq import Groq

from app.config import GROQ_API_KEY, GROQ_MODEL
from app.schemas import TravelRequest


def _date_range(request: TravelRequest) -> list[str]:
    """Return every requested calendar date, including both endpoints."""
    count = (request.end_date - request.start_date).days + 1
    return [(request.start_date + timedelta(days=i)).isoformat() for i in range(count)]


def _normalise_itinerary(raw: dict, request: TravelRequest) -> dict:
    """Ensure the response contains exactly one day for every requested date."""
    requested_dates = _date_range(request)
    returned_days = raw.get("days", [])

    # Index AI-generated days by their date. This prevents a short response
    # from silently producing a two-day itinerary for a longer trip.
    by_date = {}
    for day in returned_days if isinstance(returned_days, list) else []:
        if isinstance(day, dict) and day.get("date"):
            by_date[str(day["date"])[:10]] = day

    complete_days = []
    for index, trip_date in enumerate(requested_dates, start=1):
        day = by_date.get(trip_date)

        # If the model omitted a date, add a transparent flexible day rather
        # than inventing named attractions or silently dropping that date.
        if not day:
            day = {
                "title": "Flexible exploration day",
                "activities": [
                    {
                        "time": "09:00 AM",
                        "activity": f"Explore {request.destination} at your own pace",
                        "location": request.destination,
                        "description": (
                            "Use this day for a locally verified attraction, "
                            "neighbourhood walk, or activity that matches your interests. "
                            "Check current details before visiting."
                        ),
                        "estimated_cost": 0,
                    }
                ],
            }

        activities = day.get("activities")
        if not isinstance(activities, list) or not activities:
            activities = [
                {
                    "time": "09:00 AM",
                    "activity": f"Explore {request.destination} at your own pace",
                    "location": request.destination,
                    "description": "A flexible day. Verify local attractions and details before visiting.",
                    "estimated_cost": 0,
                }
            ]

        clean_activities = []
        for activity in activities:
            if not isinstance(activity, dict):
                continue
            clean_activities.append({
                "time": str(activity.get("time") or "Time to be decided"),
                "activity": str(activity.get("activity") or "Explore the destination"),
                "location": str(activity.get("location") or request.destination),
                "description": str(activity.get("description") or "Check local details before visiting."),
                "estimated_cost": max(0, _number(activity.get("estimated_cost"))),
            })

        if not clean_activities:
            clean_activities = [{
                "time": "09:00 AM",
                "activity": f"Explore {request.destination} at your own pace",
                "location": request.destination,
                "description": "A flexible day. Verify local attractions and details before visiting.",
                "estimated_cost": 0,
            }]

        complete_days.append({
            "day": index,
            "date": trip_date,
            "title": str(day.get("title") or f"Explore {request.destination}"),
            "activities": clean_activities,
        })

    return {
        "trip_title": str(raw.get("trip_title") or f"A journey through {request.destination}"),
        "destination": str(raw.get("destination") or request.destination),
        "overview": str(raw.get("overview") or f"A personalized {len(requested_dates)}-day trip to {request.destination}."),
        "estimated_total_cost": max(0, _number(raw.get("estimated_total_cost"))),
        "budget_currency": "INR",
        "days": complete_days,
        "travel_tips": [str(tip) for tip in raw.get("travel_tips", []) if isinstance(tip, (str, int, float))],
    }


def _number(value) -> float:
    try:
        return float(value or 0)
    except (TypeError, ValueError):
        return 0.0


def generate_itinerary(travel_request: TravelRequest):
    if not GROQ_API_KEY:
        raise ValueError("Groq API key is not configured. Add GROQ_API_KEY to backend/.env.")

    requested_dates = _date_range(travel_request)
    date_list = ", ".join(requested_dates)

    prompt = f"""
You are TripGenie AI, a careful travel itinerary planner. Return one valid JSON object only.

TRIP DETAILS
Destination: {travel_request.destination}
Start date: {travel_request.start_date.isoformat()}
End date: {travel_request.end_date.isoformat()}
EXACT REQUIRED DATES (include EVERY date exactly once): {date_list}
REQUIRED NUMBER OF DAYS: {len(requested_dates)}
Total group budget in INR: {travel_request.budget}
Number of travelers: {travel_request.travelers}
Interests: {', '.join(travel_request.interests)}
Travel style: {travel_request.travel_style}
Special requirements: {travel_request.special_requirements or 'None'}

NON-NEGOTIABLE DATE RULES
1. Return exactly {len(requested_dates)} objects in the days array.
2. Include one day for each date in this exact sequence: {date_list}.
3. Do not stop after the first two days. Do not combine dates or omit dates.
4. Each day's day number must run from 1 to {len(requested_dates)}.

For each day, provide 3 to 4 practical activities where reasonable, with time,
activity, location, description, and estimated_cost (numeric INR). Group nearby
places sensibly, allow meal/rest breaks, and avoid overloading the day. Use
recognizable attractions or neighbourhoods only when reasonably confident.
Do not invent exact opening hours, addresses, route distances, live traffic,
current prices, or guaranteed availability. Mention that details should be checked.
Keep cost estimates sensible for the given budget; do not claim prices are verified.

Return this JSON shape:
{{
  "trip_title": "A suitable trip title",
  "destination": "{travel_request.destination}",
  "overview": "A short overview",
  "estimated_total_cost": 0,
  "budget_currency": "INR",
  "days": [
    {{
      "day": 1,
      "date": "{requested_dates[0]}",
      "title": "Day title",
      "activities": [
        {{
          "time": "09:00 AM",
          "activity": "Activity name",
          "location": "Recognizable place or neighbourhood",
          "description": "Useful explanation",
          "estimated_cost": 0
        }}
      ]
    }}
  ],
  "travel_tips": ["Useful practical tip"]
}}
"""

    client = Groq(api_key=GROQ_API_KEY)
    response = client.chat.completions.create(
        model=GROQ_MODEL,
        messages=[
            {
                "role": "system",
                "content": (
                    "You create practical travel plans. Follow the exact requested "
                    "date list and number of days. Return valid JSON only."
                ),
            },
            {"role": "user", "content": prompt},
        ],
        temperature=0.4,
        response_format={"type": "json_object"},
    )

    content = response.choices[0].message.content
    if not content:
        raise ValueError("The AI returned an empty itinerary. Please try again.")

    try:
        raw = json.loads(content)
    except json.JSONDecodeError as exc:
        raise ValueError("The AI returned an unreadable itinerary. Please try again.") from exc

    return _normalise_itinerary(raw, travel_request)
