# =========================================================
# TRIPGENIE AI — REALISTIC BUDGET-AWARE ITINERARY SERVICE
# =========================================================

import json
import math
from datetime import timedelta

from google import genai
from google.genai import types
from groq import Groq

from app.config import GEMINI_API_KEY, GEMINI_MODEL, GROQ_API_KEY, GROQ_MODEL
from app.schemas import TravelRequest


def _date_range(request: TravelRequest) -> list[str]:
    count = (request.end_date - request.start_date).days + 1
    return [(request.start_date + timedelta(days=i)).isoformat() for i in range(count)]


def _number(value) -> float:
    try:
        result = float(value or 0)
        return result if math.isfinite(result) and result >= 0 else 0.0
    except (TypeError, ValueError):
        return 0.0


def _fallback_assessment(request: TravelRequest, warning: str = "") -> dict:
    """Return a complete, safe budget panel if the model omits its assessment.

    The itinerary is still checked against the submitted total budget by
    _normalise_itinerary before it can be presented as affordable.
    """
    days = len(_date_range(request))
    per_person_day = request.budget / max(1, request.travelers * days)
    return {
        "status": "tight",
        "can_generate_itinerary": True,
        "recommended_budget_min": round(request.budget * 1.25),
        "recommended_budget_max": round(request.budget * 1.6),
        "warning": warning or (
            "The AI did not return its separate budget assessment. The itinerary "
            "estimate is still checked against your total budget; verify prices "
            "and keep the emergency reserve separate."
        ),
        "adjustments": [
            "Confirm accommodation, meals and local transport costs before booking.",
            "Keep the emergency reserve separate from planned trip spending.",
            "Use public transport where it is practical and safe.",
        ],
        "shorter_trip_days": max(1, days - 1) if days > 1 else None,
        "shorter_trip_budget": None,
        "budget_per_person_per_day": round(per_person_day),
        "planned_spend_min": round(request.budget * 0.80),
        "planned_spend_max": round(request.budget * 0.85),
        "emergency_reserve_min": round(request.budget * 0.15),
        "emergency_reserve_max": round(request.budget * 0.20),
    }


def _clean_assessment(raw, request: TravelRequest) -> dict:
    if not isinstance(raw, dict):
        return _fallback_assessment(request)
    status = str(raw.get("status", "tight")).lower()
    if status not in {"comfortable", "tight", "unworkable"}:
        status = "tight"
    minimum = _number(raw.get("recommended_budget_min"))
    maximum = _number(raw.get("recommended_budget_max"))
    if minimum <= 0:
        minimum = round(request.budget * 1.2)
    if maximum < minimum:
        maximum = round(minimum * 1.25)
    adjustments = raw.get("adjustments", [])
    if not isinstance(adjustments, list):
        adjustments = []
    days = len(_date_range(request))
    shorter_days = raw.get("shorter_trip_days")
    try:
        shorter_days = int(shorter_days) if shorter_days is not None else None
    except (TypeError, ValueError):
        shorter_days = None
    if shorter_days is not None:
        shorter_days = min(days - 1, max(1, shorter_days)) if days > 1 else None
    return {
        "status": status,
        # If the model omitted this flag, allow the generated plan to continue
        # to the independent total-budget check below. Explicit False is honored.
        "can_generate_itinerary": bool(
            raw.get("can_generate_itinerary", status != "unworkable")
        ),
        "recommended_budget_min": minimum,
        "recommended_budget_max": maximum,
        "warning": str(raw.get("warning") or ""),
        "adjustments": [str(x) for x in adjustments[:8]],
        "shorter_trip_days": shorter_days,
        "shorter_trip_budget": _number(raw.get("shorter_trip_budget")) or None,
        "budget_per_person_per_day": round(
            request.budget / max(1, request.travelers * days)
        ),
        # Keep the emergency reserve separate from the planned trip spend.
        "planned_spend_min": round(request.budget * 0.80),
        "planned_spend_max": round(request.budget * 0.85),
        "emergency_reserve_min": round(request.budget * 0.15),
        "emergency_reserve_max": round(request.budget * 0.20),
    }


def _normalise_itinerary(raw: dict, request: TravelRequest) -> dict:
    if not isinstance(raw, dict):
        raise ValueError("The AI returned an invalid itinerary.")

    assessment = _clean_assessment(raw.get("budget_assessment"), request)
    requested_dates = _date_range(request)

    if not assessment["can_generate_itinerary"]:
        return {
            "trip_title": f"Budget review for {request.destination}",
            "destination": request.destination,
            "overview": assessment["warning"] or "A realistic itinerary needs a budget adjustment.",
            "estimated_total_cost": 0,
            "budget_currency": "INR",
            "days": [],
            "travel_tips": [],
            "budget_assessment": assessment,
        }

    returned_days = raw.get("days", [])
    if not isinstance(returned_days, list):
        raise ValueError("The AI returned an invalid daily itinerary.")
    by_date = {
        str(day.get("date"))[:10]: day
        for day in returned_days
        if isinstance(day, dict) and day.get("date")
    }

    complete_days = []
    for index, trip_date in enumerate(requested_dates, start=1):
        day = by_date.get(trip_date)
        if not day:
            raise ValueError(f"The AI did not generate an itinerary for {trip_date}. Please try again.")
        activities = day.get("activities")
        if not isinstance(activities, list) or not activities:
            raise ValueError(f"The AI returned no activities for {trip_date}. Please try again.")
        clean_activities = []
        for activity in activities:
            if not isinstance(activity, dict):
                continue
            clean_activities.append({
                "time": str(activity.get("time") or "Time to be decided"),
                "activity": str(activity.get("activity") or "Explore the destination"),
                "location": str(activity.get("location") or request.destination),
                "description": str(activity.get("description") or "Confirm local details before visiting."),
                "estimated_cost": _number(activity.get("estimated_cost")),
            })
        if not clean_activities:
            raise ValueError(f"The AI returned invalid activities for {trip_date}.")
        complete_days.append({
            "day": index,
            "date": trip_date,
            "title": str(day.get("title") or f"Explore {request.destination}"),
            "activities": clean_activities,
        })

    estimated_total = _number(raw.get("estimated_total_cost"))
    if estimated_total <= 0:
        raise ValueError("The AI did not provide a valid total trip cost.")

    # Never present an over-budget estimate as an affordable itinerary.
    # Return the budget guidance instead of rejecting the API request.
    if estimated_total > request.budget:
        assessment["status"] = "unworkable"
        assessment["can_generate_itinerary"] = False
        assessment["warning"] = (
            f"The realistic estimate came to ₹{estimated_total:,.0f}, above "
            f"your ₹{request.budget:,.0f} group budget. We have not labelled "
            "this plan as affordable. Increase the budget or shorten the trip."
        )
        assessment["recommended_budget_min"] = max(
            assessment["recommended_budget_min"], round(estimated_total)
        )
        assessment["recommended_budget_max"] = max(
            assessment["recommended_budget_max"],
            round(estimated_total * 1.2),
        )
        assessment["shorter_trip_days"] = (
            max(1, len(requested_dates) - 1) if len(requested_dates) > 1 else None
        )
        return {
            "trip_title": f"Budget review for {request.destination}",
            "destination": request.destination,
            "overview": assessment["warning"],
            "estimated_total_cost": 0,
            "budget_currency": "INR",
            "days": [],
            "travel_tips": [],
            "budget_assessment": assessment,
        }

    tips = raw.get("travel_tips", [])
    if not isinstance(tips, list):
        tips = []
    return {
        "trip_title": str(raw.get("trip_title") or f"A journey through {request.destination}"),
        "destination": str(raw.get("destination") or request.destination),
        "overview": str(raw.get("overview") or f"A personalized trip to {request.destination}."),
        "estimated_total_cost": estimated_total,
        "budget_currency": "INR",
        "days": complete_days,
        "travel_tips": [str(tip) for tip in tips if isinstance(tip, (str, int, float))],
        "budget_assessment": assessment,
        "budget_utilization_note": (
            "This estimate is below the preferred 80–85% planning target. "
            "The itinerary has not been padded with invented costs; check whether "
            "accommodation, intercity travel, meals, and optional experiences are included."
            if estimated_total < request.budget * 0.80 else ""
        ),
    }


def _build_prompt(request: TravelRequest) -> str:
    dates = _date_range(request)
    return f"""
You are TripGenie AI, a cautious, realistic travel planner for India and international destinations.
Return exactly one valid JSON object. Never fabricate live prices, verified availability, opening hours,
addresses, travel times, or guaranteed costs. All figures are approximate planning estimates.

TRIP
Destination: {request.destination}
Starting city (if supplied): {request.origin or "NOT PROVIDED"}
Dates: {dates[0]} through {dates[-1]} (inclusive; exactly {len(dates)} days)
Group budget: INR {request.budget:,.0f} TOTAL for the whole group
Travellers: {request.travelers}
Budget per person per day: INR {request.budget / request.travelers / len(dates):,.0f}
Travel style: {request.travel_style}
Interests: {", ".join(request.interests)}
Requirements: {request.special_requirements or "None"}

CRITICAL BUDGET DECISION
First decide whether a safe, practical, realistic trip is possible within the exact total group budget.
Use the destination, trip length, number of travellers, travel style, season/date context, and starting city
(if supplied). Do NOT use a universal fixed minimum or a simplistic per-person threshold.
A tiny budget must not be accepted just to satisfy the user. For example, INR 1,000 total for two people
for two days is generally not enough for a realistic trip; mark it unworkable and explain why.
If the budget is tight but genuinely workable, adapt the plan: prioritize free/low-cost attractions,
public transport, economical local meals, fewer paid activities, and modest realistic lodging where
overnight accommodation is needed. Do not pretend a luxury trip is luxury when it cannot be funded.
If no credible plan fits, set can_generate_itinerary=false, return no days, explain the shortfall,
give a flexible recommended total budget range, and suggest a shorter duration when useful.
Do not silently change the requested dates or number of days.
If a credible plan fits, set can_generate_itinerary=true and create an enjoyable, worthwhile plan
that makes sensible use of the submitted budget. The user is NOT asking for the cheapest possible trip
or maximum savings. Prefer good-value experiences, comfortable practical choices, enjoyable meals,
and enough meaningful activities over repeatedly choosing the lowest-cost option.
BUDGET ALLOCATION RULE: Aim for the planned trip expenses to total about 80–85% of the full group
budget. Keep the remaining 15–20% clearly separate as an EMERGENCY RESERVE. For example, with
INR 12,000, aim for roughly INR 9,600–10,200 in planned trip expenses and INR 1,800–2,400 reserved
for emergencies. Do not include the emergency reserve in estimated_total_cost or activity costs.
This is a planning target, not permission to invent or inflate prices. Never add fake purchases,
unnecessary paid activities, or unsupported costs just to reach 80%. If genuinely realistic costs are
lower, provide the honest lower estimate and clearly explain what is excluded or why more spend is
not necessary. If the target can be reached with worthwhile options, include those options in the plan.
Estimated total must be <= the submitted budget.
The estimate must include lodging, food, local transport and activities. Include intercity travel only
when a starting city is supplied; otherwise explicitly state that travel to/from the destination is excluded.
Do not count the same cost twice. Activity estimated_cost should represent the cost for the whole group
for that activity, not each traveller.
Recommended budget range must be contextual, flexible, and in INR for the full group and full requested
duration, not a fixed universal number. It is a planning range, not a quote.
For a shorter alternative, suggest shorter_trip_days and shorter_trip_budget only when meaningful.

ACTIVITY AND DATE RULES
Return exactly one day for each date, every date once and in order. For each day include 2-4 sensible
activities with rest/meal breaks. Use recognizable place names/neighbourhoods; don't invent addresses.
Avoid unsafe or age-restricted activities. Keep practical costs honest.

JSON SHAPE
{{
 "trip_title":"...",
 "destination":"{request.destination}",
 "overview":"Explain the plan and any limitations; mention whether intercity travel is excluded.",
 "estimated_total_cost":0,
 "budget_currency":"INR",
 "budget_assessment":{{
   "status":"comfortable | tight | unworkable",
   "can_generate_itinerary":true,
   "recommended_budget_min":0,
   "recommended_budget_max":0,
   "warning":"Short honest warning or empty string",
   "adjustments":["..."],
   "shorter_trip_days":null,
   "shorter_trip_budget":null
 }},
"budget_utilization_note":"If estimated trip expenses are below 80% of the submitted budget, explain honestly why; never invent costs.",
 "days":[{{"day":1,"date":"{dates[0]}","title":"...","activities":[
   {{"time":"09:00 AM","activity":"...","location":"...","description":"...","estimated_cost":0}}
 ]}}],
 "travel_tips":["..."]
}}
"""


def _generate_with_gemini(prompt: str) -> dict:
    client = genai.Client(
        api_key=GEMINI_API_KEY,
        # Google Gen AI HttpOptions timeout is expressed in milliseconds.
        http_options=types.HttpOptions(timeout=25000),
    )
    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction="Be realistic about travel budgets. Return valid JSON only.",
            temperature=0.2,
            response_mime_type="application/json",
        ),
    )
    if not response.text:
        raise ValueError("Gemini returned an empty response.")
    return json.loads(response.text)


def _generate_with_groq(prompt: str) -> dict:
    # Groq's timeout is expressed in seconds (not milliseconds).
    client = Groq(api_key=GROQ_API_KEY, timeout=25.0, max_retries=0)
    response = client.chat.completions.create(
        model=GROQ_MODEL,
        messages=[
            {"role": "system", "content": "Be realistic about travel budgets. Return valid JSON only."},
            {"role": "user", "content": prompt},
        ],
        temperature=0.2,
        response_format={"type": "json_object"},
    )
    content = response.choices[0].message.content
    if not content:
        raise ValueError("Groq returned an empty response.")
    return json.loads(content)


def generate_itinerary(request: TravelRequest) -> dict:
    prompt = _build_prompt(request)
    errors = []
    if GEMINI_API_KEY:
        try:
            return _normalise_itinerary(_generate_with_gemini(prompt), request)
        except Exception as error:
            errors.append(f"Gemini: {type(error).__name__}: {error}")
            print(f"TripGenie Gemini provider failed ({type(error).__name__}). Trying backup provider.")
    if GROQ_API_KEY:
        try:
            return _normalise_itinerary(_generate_with_groq(prompt), request)
        except Exception as error:
            errors.append(f"Groq: {type(error).__name__}: {error}")
            print(f"TripGenie Groq backup failed ({type(error).__name__}).")
    if errors:
        raise ValueError(
            "TripGenie could not produce a reliable budget assessment or itinerary. "
            "Please retry shortly. If this continues, check your AI provider settings."
        )
    raise ValueError("No AI provider is configured. Add GEMINI_API_KEY or GROQ_API_KEY to backend/.env.")
