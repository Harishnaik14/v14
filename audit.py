import logging
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

LOG_FILE = BASE_DIR / "ghost_paper_audit.log"

logging.basicConfig(
    filename=LOG_FILE,
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)


def record_event(event, result):

    if result:
        logging.info("%s: SUCCESS", event)

    else:
        logging.warning("%s: FAILED", event)


def record_release():

    logging.info("QUESTION PAPER RELEASED SUCCESSFULLY")


def record_failure(reason):

    logging.warning("DECRYPTION BLOCKED: %s", reason)