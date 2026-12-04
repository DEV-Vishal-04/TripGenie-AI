# =========================================================
# TRIPGENIE AI — REQUEST VALIDATION
# =========================================================

from datetime import date
import math

from pydantic import BaseModel, Field, model_validator


class TravelRequest(BaseModel):
    """Validated information submitted by the React trip planner."""

    destination: str = Field(..., min_length=2, max_length=100)
    origin: str | None = Field(default=None, max_length=100)
    start_date: date
    end_date: date
    budget: float = Field(..., gt=0, allow_inf_nan=False)
    travelers: int = Field(default=1, ge=1, le=20)
    interests: list[str] = Field(..., min_length=1, max_length=6)
    travel_style: str = Field(default="Balanced", max_length=40)
    special_requirements: str | None = Field(default=None, max_length=500)

    @model_validator(mode="after")
    def validate_trip(self):
        if self.start_date < date.today():
            raise ValueError("Travel start date cannot be in the past.")
        if self.end_date < self.start_date:
            raise ValueError("End date cannot be before start date.")

        days = (self.end_date - self.start_date).days + 1
        if days > 21:
            raise ValueError("Trips can be a maximum of 21 days in this version.")

        # A small universal sanity guard only blocks budgets that cannot
        # reasonably cover even minimal on-ground essentials. It is not a
        # recommended budget and does not decide destination/style feasibility.
        absolute_floor = (250 * self.travelers * days) + 300
        if self.budget < absolute_floor:
            raise ValueError(
                f"₹{self.budget:,.0f} is below the basic planning floor of "
                f"₹{absolute_floor:,.0f} for {self.travelers} traveller(s) "
                f"over {days} day(s). Increase the budget or shorten the trip. "
                "This is a minimum sanity check, not a suggested travel budget."
            )
        return self
