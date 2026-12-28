"""Configuration for independent AnimeForge installations. No provider calls."""
import json
import os
import re
from pathlib import Path
from urllib.parse import urlparse

CONFIG_PATH = Path(__file__).with_name("fight.json")


def read_fight(path=CONFIG_PATH):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("fight.json must be an object")
    for key in ("title", "character_description", "style"):
        if not isinstance(data.get(key), str) or not data[key].strip() or len(data[key]) > 1500:
            raise ValueError(f"fight.json requires a non-empty {key} (max 1500 characters)")
    shots = data.get("shots")
    if not isinstance(shots, list) or len(shots) != 5 or any(
        not isinstance(shot, str) or not shot.strip() or len(shot) > 1500 for shot in shots
    ):
        raise ValueError("fight.json requires exactly five non-empty shot descriptions")
    budget = data.get("max_credits", 60)
    if type(budget) is not int or budget not in range(50, 101, 10):
        raise ValueError("max_credits must be 50–100 in increments of ten")
    direction = os.getenv("FLOW_FIGHT_PROMPT", "").strip()
    if len(direction) > 1500:
        raise ValueError("Custom fight direction must be at most 1500 characters")
    data["max_credits"] = budget
    data["direction"] = direction
    return data


def read_profile(raw):
    if not raw:
        raise ValueError("Missing FLOW_PROFILE repository secret")
    try:
        profile = json.loads(raw)
    except (ValueError, TypeError):
        raise ValueError("FLOW_PROFILE must be a JSON object") from None
    if not isinstance(profile, dict):
        raise ValueError("FLOW_PROFILE must be a JSON object")
    project = profile.get("project_url", "")
    if not isinstance(project, str):
        raise ValueError("FLOW_PROFILE requires a Google Flow project URL")
    url = urlparse(project)
    if (
        url.scheme != "https"
        or url.netloc != "flow.google.com"
        or not re.fullmatch(r"/(?:u/\d+/)?project/[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}/?", url.path)
        or url.query
        or url.fragment
    ):
        raise ValueError("Use an HTTPS flow.google.com project URL, without query parameters")
    email = profile.get("account_email", "")
    if not isinstance(email, str) or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
        raise ValueError("FLOW_PROFILE requires the email of the intended Google account")
    reference = profile.get("reference_title", "")
    if not isinstance(reference, str) or not reference.strip() or len(reference) > 150:
        raise ValueError("FLOW_PROFILE requires the exact title of a reference image in the project")
    return {"project_url": project, "account_email": email, "reference_title": reference}


def validate_environment():
    fight = read_fight()
    profile = read_profile(os.getenv("FLOW_PROFILE", ""))
    for secret in ("BROWSERBASE_API_KEY", "BROWSERBASE_CONTEXT_ID"):
        if not os.getenv(secret, "").strip():
            raise ValueError(f"Missing {secret} repository secret")
    return profile, fight


if __name__ == "__main__":
    try:
        _, fight = validate_environment()
    except (ValueError, OSError) as exc:
        print(f"Configuration error: {exc}")
        raise SystemExit(1) from None
    print(f"Configuration validated: five shots, credit request cap {fight['max_credits']}.")
    print("No browser session or generation request was made.")
