from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

# Examination configuration
EXAM_DATE = "2026-12-11"
EXAM_TIME = "00:18"

# Allow release for 90 minutes
RELEASE_WINDOW_MINUTES = 90

IST = ZoneInfo("Asia/Kolkata")


def get_current_time():
    return datetime.now(IST)


def get_release_window():
    exam_datetime = datetime.strptime(
        f"{EXAM_DATE} {EXAM_TIME}",
        "%Y-%m-%d %H:%M"
    ).replace(tzinfo=IST)

    release_end = exam_datetime + timedelta(
        minutes=RELEASE_WINDOW_MINUTES
    )

    return exam_datetime, release_end


def verify_date():

    current_date = get_current_time().date()
    exam_datetime, release_end = get_release_window()

    return exam_datetime.date() <= current_date <= release_end.date()


def verify_time():

    now = get_current_time()
    exam_datetime, release_end = get_release_window()

    return exam_datetime <= now <= release_end


def verify_release_time():

    now = get_current_time()
    exam_datetime, release_end = get_release_window()

    return exam_datetime <= now <= release_end