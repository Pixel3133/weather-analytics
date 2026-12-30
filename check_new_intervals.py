"""Legacy entry point for the same full-history check."""
from check_final_intervals import intervals
from weather_checks import run


if __name__ == "__main__":
    raise SystemExit(run(intervals))
