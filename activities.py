"""
activities.py - Business logic, validation, analytics, CSV export, and sample
data helpers for the NSS Volunteer Hours Logger.
"""

from datetime import date, datetime
import math
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd

TARGET_HOURS = 120.0

ACTIVITY_TYPES: List[str] = [
    "Community Service",
    "Cleanliness Drive",
    "Tree Plantation",
    "Blood Donation Camp",
    "Awareness Campaign",
    "Health Camp",
    "Disaster Relief",
    "Other",
]

MAX_HOURS_PER_ACTIVITY = 240.0


def validate_activity_input(
    activity_name: str,
    activity_date: Any,
    activity_type: str,
    hours: Any,
    description: str = "",
) -> Tuple[bool, List[str], Optional[Dict[str, Any]]]:
    """
    Validate user-supplied volunteer activity fields.

    Returns (is_valid, error_messages, cleaned_data_or_none).
    """
    errors: List[str] = []

    cleaned_name = (activity_name or "").strip()
    if not cleaned_name:
        errors.append("Activity name is required.")
    elif len(cleaned_name) > 120:
        errors.append("Activity name must be 120 characters or fewer.")

    # Parse and normalize the activity date to YYYY-MM-DD.
    cleaned_date: Optional[str] = None
    if isinstance(activity_date, datetime):
        cleaned_date = activity_date.date().isoformat()
    elif isinstance(activity_date, date):
        cleaned_date = activity_date.isoformat()
    elif isinstance(activity_date, str) and activity_date.strip():
        try:
            cleaned_date = date.fromisoformat(activity_date.strip()).isoformat()
        except ValueError:
            errors.append("Activity date must be a valid date (YYYY-MM-DD).")
    else:
        errors.append("Activity date is required.")

    if activity_type not in ACTIVITY_TYPES:
        errors.append("Please select a valid activity type.")

    # Validate hours: must be finite, strictly positive, and within a sensible cap.
    cleaned_hours: Optional[float] = None
    try:
        parsed_hours = float(hours)
        if not math.isfinite(parsed_hours):
            errors.append("Volunteer hours must be a valid finite number.")
        elif parsed_hours <= 0:
            errors.append("Volunteer hours must be greater than 0.")
        elif parsed_hours > MAX_HOURS_PER_ACTIVITY:
            errors.append(
                f"Volunteer hours per entry cannot exceed {int(MAX_HOURS_PER_ACTIVITY)} hours."
            )
        else:
            cleaned_hours = round(parsed_hours, 2)
    except (TypeError, ValueError):
        errors.append("Volunteer hours must be a numeric value.")

    cleaned_description = (description or "").strip()
    if len(cleaned_description) > 1000:
        errors.append("Description must be 1000 characters or fewer.")

    if errors:
        return False, errors, None

    return (
        True,
        [],
        {
            "activity_name": cleaned_name,
            "activity_date": cleaned_date,
            "activity_type": activity_type,
            "hours": cleaned_hours,
            "description": cleaned_description,
        },
    )


def calculate_volunteer_summary(
    activities: List[Dict[str, Any]],
    target_hours: float = TARGET_HOURS,
) -> Dict[str, Any]:
    """Compute completed hours, remaining hours, completion %, and eligibility."""
    total_hours = round(sum(float(item["hours"]) for item in activities), 2)
    remaining_hours = round(max(0.0, target_hours - total_hours), 2)
    raw_percentage = round((total_hours / target_hours) * 100.0, 1) if target_hours > 0 else 0.0
    completion_percentage = min(100.0, raw_percentage)
    progress_ratio = min(1.0, total_hours / target_hours) if target_hours > 0 else 0.0
    total_activities = len(activities)
    is_eligible = total_hours >= target_hours

    if is_eligible:
        eligibility_status = "Eligible for Certificate"
        encouraging_message = (
            f"Congratulations! You have completed {total_hours:.1f} volunteer hours "
            f"and fulfilled the {int(target_hours)}-hour NSS requirement. "
            "You can now generate and download your official NSS Volunteer Certificate."
        )
    else:
        eligibility_status = "Not Eligible"
        if total_hours == 0:
            encouraging_message = (
                f"Start logging your NSS activities! You need {int(target_hours)} hours "
                "to become eligible for your NSS Volunteer Certificate."
            )
        elif completion_percentage < 50:
            encouraging_message = (
                f"Great start! You have logged {total_hours:.1f} hours so far. "
                f"Only {remaining_hours:.1f} more hours to reach your {int(target_hours)}-hour goal."
            )
        elif completion_percentage < 85:
            encouraging_message = (
                f"Keep up the momentum! You are more than halfway there with "
                f"{total_hours:.1f} hours completed and {remaining_hours:.1f} hours remaining."
            )
        else:
            encouraging_message = (
                f"Almost there! Just {remaining_hours:.1f} more volunteer hours needed "
                "to unlock your NSS Volunteer Certificate!"
            )

    return {
        "total_hours": total_hours,
        "remaining_hours": remaining_hours,
        "completion_percentage": completion_percentage,
        "raw_percentage": raw_percentage,
        "progress_ratio": progress_ratio,
        "total_activities": total_activities,
        "is_eligible": is_eligible,
        "eligibility_status": eligibility_status,
        "encouraging_message": encouraging_message,
        "target_hours": target_hours,
    }


def activities_to_dataframe(activities: List[Dict[str, Any]]) -> pd.DataFrame:
    """Convert activity dictionaries into a typed Pandas DataFrame."""
    if not activities:
        return pd.DataFrame(
            columns=[
                "id",
                "activity_name",
                "activity_date",
                "activity_type",
                "hours",
                "description",
                "created_at",
                "updated_at",
            ]
        )

    df = pd.DataFrame(activities)
    df["hours"] = pd.to_numeric(df["hours"], errors="coerce").fillna(0.0)
    df["parsed_date"] = pd.to_datetime(df["activity_date"], errors="coerce").dt.date
    return df


def filter_activities(
    df: pd.DataFrame,
    search_query: str = "",
    selected_types: Optional[List[str]] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
) -> pd.DataFrame:
    """Filter an activities DataFrame by text query, activity types, and date range."""
    if df.empty:
        return df

    filtered = df.copy()

    if selected_types:
        filtered = filtered[filtered["activity_type"].isin(selected_types)]

    if start_date is not None:
        filtered = filtered[filtered["parsed_date"] >= start_date]

    if end_date is not None:
        filtered = filtered[filtered["parsed_date"] <= end_date]

    query = (search_query or "").strip().lower()
    if query:
        name_match = filtered["activity_name"].str.lower().str.contains(query, na=False)
        desc_match = filtered["description"].str.lower().str.contains(query, na=False)
        filtered = filtered[name_match | desc_match]

    return filtered


def summarize_by_activity_type(activities: List[Dict[str, Any]]) -> pd.DataFrame:
    """Return total hours and activity counts grouped by activity type."""
    if not activities:
        return pd.DataFrame(columns=["Activity Type", "Total Hours", "Activities Count"])

    df = activities_to_dataframe(activities)
    grouped = (
        df.groupby("activity_type", as_index=False)
        .agg(
            Total_Hours=("hours", "sum"),
            Activities_Count=("id", "count"),
        )
        .rename(
            columns={
                "activity_type": "Activity Type",
                "Total_Hours": "Total Hours",
                "Activities_Count": "Activities Count",
            }
        )
        .sort_values(by="Total Hours", ascending=False)
        .reset_index(drop=True)
    )
    grouped["Total Hours"] = grouped["Total Hours"].round(2)
    return grouped


def prepare_export_dataframe(activities: List[Dict[str, Any]]) -> pd.DataFrame:
    """Build a clean DataFrame formatted for CSV export."""
    export_columns = [
        "Activity name",
        "Date",
        "Activity type",
        "Volunteer hours",
        "Description",
    ]
    if not activities:
        return pd.DataFrame(columns=export_columns)

    df = pd.DataFrame(activities)
    export_df = pd.DataFrame(
        {
            "Activity name": df["activity_name"],
            "Date": df["activity_date"],
            "Activity type": df["activity_type"],
            "Volunteer hours": pd.to_numeric(df["hours"], errors="coerce").round(2),
            "Description": df["description"].fillna(""),
        }
    )
    return export_df


def prepare_csv_bytes(activities: List[Dict[str, Any]]) -> bytes:
    """Serialize all recorded volunteer activities to UTF-8 CSV bytes via Pandas."""
    export_df = prepare_export_dataframe(activities)
    return export_df.to_csv(index=False).encode("utf-8-sig")


def get_sample_activities() -> List[Dict[str, Any]]:
    """
    Return realistic sample NSS activities covering all 8 categories.
    Total = 95.0 hours, leaving 25.0 hours so users can test tracking and
    easily add one more camp/event to unlock the 120-hour certificate.
    """
    return [
        {
            "activity_name": "Campus Swachhata Abhiyan",
            "activity_date": "2026-08-15",
            "activity_type": "Cleanliness Drive",
            "hours": 10.0,
            "description": "Cleaned the college campus, sorted recyclable waste, and painted awareness bins.",
        },
        {
            "activity_name": "Monsoon Sapling Plantation Drive",
            "activity_date": "2026-08-24",
            "activity_type": "Tree Plantation",
            "hours": 12.0,
            "description": "Planted 80 native saplings along the adopted village road and installed tree guards.",
        },
        {
            "activity_name": "Annual Red Cross Blood Donation Camp",
            "activity_date": "2026-09-05",
            "activity_type": "Blood Donation Camp",
            "hours": 10.0,
            "description": "Assisted with donor registration, refreshment distribution, and post-donation care.",
        },
        {
            "activity_name": "Digital Literacy Workshop for Senior Citizens",
            "activity_date": "2026-09-18",
            "activity_type": "Community Service",
            "hours": 14.0,
            "description": "Taught smartphone basics, UPI safety, and online bill payments to local residents.",
        },
        {
            "activity_name": "Road Safety & Helmet Awareness Rally",
            "activity_date": "2026-10-02",
            "activity_type": "Awareness Campaign",
            "hours": 8.0,
            "description": "Organized street plays and distributed safety pamphlets at major town junctions.",
        },
        {
            "activity_name": "Rural Eye & Dental Screening Camp",
            "activity_date": "2026-10-19",
            "activity_type": "Health Camp",
            "hours": 15.0,
            "description": "Coordinated patient queues and assisted doctors in the adopted village primary school.",
        },
        {
            "activity_name": "Flood Relief Kit Packing & Distribution",
            "activity_date": "2026-11-08",
            "activity_type": "Disaster Relief",
            "hours": 16.0,
            "description": "Assembled and distributed dry rations, blankets, and hygiene kits with local authorities.",
        },
        {
            "activity_name": "NSS Orientation & First-Aid Training",
            "activity_date": "2026-11-22",
            "activity_type": "Other",
            "hours": 10.0,
            "description": "Completed basic CPR and emergency first-aid preparedness training for volunteers.",
        },
    ]
