"""
High School Management System API

A super simple FastAPI application that allows students to view and sign up
for extracurricular activities at Mergington High School.
"""

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
import copy
import json
import os
from pathlib import Path
import tempfile

app = FastAPI(title="Mergington High School API",
              description="API for viewing and signing up for extracurricular activities")

# Mount the static files directory
current_dir = Path(__file__).parent
app.mount("/static", StaticFiles(directory=os.path.join(Path(__file__).parent,
          "static")), name="static")

# Default activity data
DEFAULT_ACTIVITIES = {
    "Chess Club": {
        "description": "Learn strategies and compete in chess tournaments",
        "schedule": "Fridays, 3:30 PM - 5:00 PM",
        "max_participants": 12,
        "participants": ["michael@mergington.edu", "daniel@mergington.edu"]
    },
    "Programming Class": {
        "description": "Learn programming fundamentals and build software projects",
        "schedule": "Tuesdays and Thursdays, 3:30 PM - 4:30 PM",
        "max_participants": 20,
        "participants": ["emma@mergington.edu", "sophia@mergington.edu"]
    },
    "Gym Class": {
        "description": "Physical education and sports activities",
        "schedule": "Mondays, Wednesdays, Fridays, 2:00 PM - 3:00 PM",
        "max_participants": 30,
        "participants": ["john@mergington.edu", "olivia@mergington.edu"]
    },
    "Soccer Team": {
        "description": "Join the school soccer team and compete in matches",
        "schedule": "Tuesdays and Thursdays, 4:00 PM - 5:30 PM",
        "max_participants": 22,
        "participants": ["liam@mergington.edu", "noah@mergington.edu"]
    },
    "Basketball Team": {
        "description": "Practice and play basketball with the school team",
        "schedule": "Wednesdays and Fridays, 3:30 PM - 5:00 PM",
        "max_participants": 15,
        "participants": ["ava@mergington.edu", "mia@mergington.edu"]
    },
    "Art Club": {
        "description": "Explore your creativity through painting and drawing",
        "schedule": "Thursdays, 3:30 PM - 5:00 PM",
        "max_participants": 15,
        "participants": ["amelia@mergington.edu", "harper@mergington.edu"]
    },
    "Drama Club": {
        "description": "Act, direct, and produce plays and performances",
        "schedule": "Mondays and Wednesdays, 4:00 PM - 5:30 PM",
        "max_participants": 20,
        "participants": ["ella@mergington.edu", "scarlett@mergington.edu"]
    },
    "Math Club": {
        "description": "Solve challenging problems and participate in math competitions",
        "schedule": "Tuesdays, 3:30 PM - 4:30 PM",
        "max_participants": 10,
        "participants": ["james@mergington.edu", "benjamin@mergington.edu"]
    },
    "Debate Team": {
        "description": "Develop public speaking and argumentation skills",
        "schedule": "Fridays, 4:00 PM - 5:30 PM",
        "max_participants": 12,
        "participants": ["charlotte@mergington.edu", "henry@mergington.edu"]
    }
}

current_dir = Path(__file__).parent
ACTIVITY_STORAGE_PATH = Path(
    os.getenv("ACTIVITIES_STORAGE_PATH", current_dir / "activities.json")
)


def validate_activities(data):
    """Validate persisted activity data and return a clear error for bad storage."""
    if not isinstance(data, dict):
        raise RuntimeError("Activity storage must contain a JSON object")

    for name, activity in data.items():
        if not isinstance(name, str) or not isinstance(activity, dict):
            raise RuntimeError("Activity storage contains an invalid activity")
        required_fields = {"description", "schedule", "max_participants", "participants"}
        if not required_fields.issubset(activity):
            raise RuntimeError(f"Activity '{name}' is missing required fields")
        if not isinstance(activity["description"], str) or not isinstance(activity["schedule"], str):
            raise RuntimeError(f"Activity '{name}' contains invalid text fields")
        if not isinstance(activity["max_participants"], int):
            raise RuntimeError(f"Activity '{name}' has an invalid max_participants value")
        if not isinstance(activity["participants"], list) or not all(
            isinstance(email, str) for email in activity["participants"]
        ):
            raise RuntimeError(f"Activity '{name}' has an invalid participants list")


def load_activities():
    if not ACTIVITY_STORAGE_PATH.exists():
        data = copy.deepcopy(DEFAULT_ACTIVITIES)
        save_activities(data)
        return data

    try:
        with ACTIVITY_STORAGE_PATH.open("r", encoding="utf-8") as storage:
            data = json.load(storage)
        validate_activities(data)
        return data
    except json.JSONDecodeError as error:
        raise RuntimeError(
            f"Activity storage at {ACTIVITY_STORAGE_PATH} contains invalid JSON: {error}"
        ) from error
    except OSError as error:
        raise RuntimeError(
            f"Could not read activity storage at {ACTIVITY_STORAGE_PATH}: {error}"
        ) from error


def save_activities(data):
    validate_activities(data)
    ACTIVITY_STORAGE_PATH.parent.mkdir(parents=True, exist_ok=True)
    temp_path = None

    try:
        with tempfile.NamedTemporaryFile(
            "w",
            encoding="utf-8",
            dir=ACTIVITY_STORAGE_PATH.parent,
            delete=False,
        ) as storage:
            json.dump(data, storage, indent=2)
            storage.write("\n")
            temp_path = Path(storage.name)
        os.replace(temp_path, ACTIVITY_STORAGE_PATH)
    except (OSError, TypeError, ValueError) as error:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)
        raise RuntimeError(
            f"Could not persist activity storage at {ACTIVITY_STORAGE_PATH}: {error}"
        ) from error


# Persistent activity database
activities = load_activities()


@app.get("/")
def root():
    return RedirectResponse(url="/static/index.html")


@app.get("/activities")
def get_activities():
    return activities


@app.post("/activities/{activity_name}/signup")
def signup_for_activity(activity_name: str, email: str):
    """Sign up a student for an activity"""
    # Validate activity exists
    if activity_name not in activities:
        raise HTTPException(status_code=404, detail="Activity not found")

    # Get the specific activity
    activity = activities[activity_name]

    # Validate student is not already signed up
    if email in activity["participants"]:
        raise HTTPException(
            status_code=400,
            detail="Student is already signed up"
        )

    # Add student
    activity["participants"].append(email)
    save_activities(activities)
    return {"message": f"Signed up {email} for {activity_name}"}


@app.delete("/activities/{activity_name}/unregister")
def unregister_from_activity(activity_name: str, email: str):
    """Unregister a student from an activity"""
    # Validate activity exists
    if activity_name not in activities:
        raise HTTPException(status_code=404, detail="Activity not found")

    # Get the specific activity
    activity = activities[activity_name]

    # Validate student is signed up
    if email not in activity["participants"]:
        raise HTTPException(
            status_code=400,
            detail="Student is not signed up for this activity"
        )

    # Remove student
    activity["participants"].remove(email)
    save_activities(activities)
    return {"message": f"Unregistered {email} from {activity_name}"}
