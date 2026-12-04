# =========================================================
# TRIPGENIE AI — REQUEST VALIDATION
# =========================================================

from datetime import date
from pydantic import BaseModel, Field, model_validator


class TravelRequest(BaseModel):
    """Validated information submitted by the React trip planner."""

    destination: str = Field(..., min_length=2, max_length=100)
    start_date: date
    end_date: date
    budget: float = Field(..., gt=0)
    travelers: int = Field(default=1, ge=1, le=20)
    interests: list[str] = Field(..., min_length=1)
    travel_style: str = Field(default="Balanced", max_length=40)
    special_requirements: str | None = Field(default=None, max_length=500)

    @model_validator(mode="after")
    def validate_dates(self):
        # Reject yesterday and any earlier date on the server as well as in UI.
        if self.start_date < date.today():
            raise ValueError("Travel start date cannot be in the past.")

        if self.end_date < self.start_date:
            raise ValueError("End date cannot be before start date.")

        # Guard against accidental extremely large AI requests.
        if (self.end_date - self.start_date).days > 20:
            raise ValueError("Trips can be a maximum of 21 days in this version.")

        return self
