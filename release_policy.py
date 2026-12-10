from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

# Examination configuration
EXAM_DATE = "2026-12-10"
EXAM_TIME = "23:45"

# Allow release for 15 minutes
RELEASE_WINDOW_MINUTES = 90

IST = ZoneInfo("Asia/Kolkata")


def get_current_time():
    return datetime.now(IST)


def verify_date():

    current_date = get_current_time().date()

    exam_date = datetime.strptime(
        EXAM_DATE, "%Y-%m-%d"
    ).date()

    return current_date == exam_date


def verify_time():

    now = get_current_time()

    exam_datetime = datetime.strptime(
        f"{EXAM_DATE} {EXAM_TIME}",
        "%Y-%m-%d %H:%M"
    ).replace(tzinfo=IST)

    release_end = exam_datetime + timedelta(
        minutes=RELEASE_WINDOW_MINUTES
    )

    return exam_datetime <= now <= release_end


def verify_release_time():

    return verify_date() and verify_time()