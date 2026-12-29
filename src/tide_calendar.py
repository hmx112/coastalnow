"""Shared 90-day NOAA high/low calendar cache. No synthetic predictions."""
from __future__ import annotations
import argparse
import json
from datetime import datetime, date, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo
from generate_tides import api_get, validate_hilo, atomic_json_write
from locations import LOCATIONS

PUBLIC = Path(__file__).resolve().parents[1] / "public"
DAYS = 90
REFRESH_DAYS = 14

def cache_path(root, loc):
    return root / "data" / "tide-calendar" / (loc["station"] + ".json")

def valid_cache(data, loc, today):
    try:
        start = date.fromisoformat(data["start"])
        end = date.fromisoformat(data["end"])
        if not (data["source"] == "NOAA/NOS/CO-OPS" and data["station"] == loc["station"]
                and data["timezone"] == loc["timezone"] and data["datum"] == "MLLW"
                and data["units"] == "feet" and start <= today <= end
                and 0 <= (end-start).days < DAYS):
            return False
        events = validate_hilo(data["events"], start, end, ZoneInfo(loc["timezone"]))
        # Reject truncated responses with missing calendar days.
        return len({e["t"][:10] for e in events}) == (end-start).days + 1
    except (KeyError, TypeError, ValueError, AttributeError, OverflowError):
        return False

def read_cache(root, loc, today):
    try:
        data = json.loads(cache_path(root, loc).read_text(encoding="utf-8"))
        return data if valid_cache(data, loc, today) else None
    except (OSError, ValueError):
        return None

def refresh(root=PUBLIC, locations=LOCATIONS, force=False):
    failed = []
    seen = set()
    for loc in locations.values():
        if loc["status"] != "Live NOAA" or loc["station"] in seen:
            continue
        seen.add(loc["station"])
        today = datetime.now(ZoneInfo(loc["timezone"])).date()
        old = read_cache(root, loc, today)
        if old and not force and (date.fromisoformat(old["end"])-today).days >= DAYS-REFRESH_DAYS:
            continue
        end = today + timedelta(days=DAYS-1)
        try:
            payload = api_get(loc, {"product":"predictions", "interval":"hilo",
                "begin_date":today.strftime("%Y%m%d"), "end_date":end.strftime("%Y%m%d")})
            events = validate_hilo(payload["predictions"], today, end, ZoneInfo(loc["timezone"]))
            data = {"source":"NOAA/NOS/CO-OPS", "station":loc["station"], "timezone":loc["timezone"],
                "datum":"MLLW", "units":"feet", "start":today.isoformat(), "end":end.isoformat(),
                "fetched_at":datetime.now(timezone.utc).isoformat(), "events":events}
            if not valid_cache(data, loc, today):
                raise ValueError("Incomplete NOAA calendar")
            path = cache_path(root, loc)
            path.parent.mkdir(parents=True, exist_ok=True)
            atomic_json_write(path, data)
            print("Calendar refreshed:", loc["station"], len(events))
        except Exception as exc:
            failed.append(loc["station"])
            print("Calendar refresh failed:", loc["station"], exc, "existing valid cache:", bool(old))
    return failed

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    return 1 if refresh(force=args.force) else 0

if __name__ == "__main__":
    raise SystemExit(main())
