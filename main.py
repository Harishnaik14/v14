import os
import base64
import html
import logging

from pathlib import Path
from io import BytesIO
from pydantic import BaseModel

from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer
)

from encryption import encrypt_data, decrypt_data

from key_manager import get_secure_master_key

from release_policy import verify_release_time

from location_verify import verify_location


from audit import record_event, record_release, record_failure

# ==========================================
# CONFIGURATION
# ==========================================

app = FastAPI(title="GHOST PAPER Secure System")

logging.basicConfig(level=logging.INFO)

logger = logging.getLogger("ghost_paper")

BASE_DIR = Path(__file__).resolve().parent

INPUT_FILE = BASE_DIR / "questions.txt"

ENCRYPTED_DIR = BASE_DIR / "encrypted_papers"

ENCRYPTED_FILE = ENCRYPTED_DIR / "questions.enc"

ENCRYPTED_DIR.mkdir(exist_ok=True)


# ==========================================
# MASTER KEY
# ==========================================

def get_master_key():

    key_value = os.environ.get("GHOST_MASTER_KEY")

    if not key_value:
        raise RuntimeError(
            "GHOST_MASTER_KEY environment variable is missing."
        )

    try:
        master_key = base64.b64decode(
            key_value,
            validate=True
        )
    except Exception:
        raise RuntimeError("Invalid master key encoding.")

    if len(master_key) != 32:
        raise RuntimeError(
            "Master key must contain exactly 32 bytes."
        )

    return master_key


# ==========================================
# TXT TO PDF CONVERSION
# ==========================================

def convert_text_to_pdf(text_data):

    text = text_data.decode("utf-8")

    pdf_buffer = BytesIO()

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "PaperTitle",
        parent=styles["Title"],
        fontSize=17,
        alignment=TA_CENTER,
        spaceAfter=20
    )

    topic_style = ParagraphStyle(
        "TopicHeading",
        parent=styles["Heading2"],
        fontSize=13,
        spaceBefore=15,
        spaceAfter=10,
        keepWithNext=True
    )

    question_style = ParagraphStyle(
        "Question",
        parent=styles["Normal"],
        fontSize=10.5,
        leading=15,
        spaceBefore=8,
        spaceAfter=4
    )

    option_style = ParagraphStyle(
        "Option",
        parent=styles["Normal"],
        fontSize=10,
        leading=14,
        leftIndent=20,
        spaceAfter=2
    )

    document = SimpleDocTemplate(
        pdf_buffer,
        pagesize=A4,
        rightMargin=20 * mm,
        leftMargin=20 * mm,
        topMargin=20 * mm,
        bottomMargin=20 * mm
    )

    elements = []

    elements.append(
        Paragraph(
            "GHOST PAPER",
            title_style
        )
    )

    elements.append(
        Paragraph(
            "MULTIPLE CHOICE QUESTION PAPER",
            styles["Heading2"]
        )
    )

    elements.append(Spacer(1, 15))

    for line in text.splitlines():

        line = line.strip()

        if not line:
            elements.append(Spacer(1, 4))
            continue

        safe_line = html.escape(line)

        # Topic headings
        if line in [
            "Mechanics & Properties of Matter",
            "Heat & Thermodynamics",
            "Waves & Sound",
            "Electricity & Magnetism",
            "Optics",
            "Modern Physics"
        ]:

            elements.append(
                Paragraph(safe_line, topic_style)
            )

        # MCQ options
        elif line.startswith((
            "A)", "B)", "C)", "D)"
        )):

            elements.append(
                Paragraph(safe_line, option_style)
            )

        # Questions
        else:

            elements.append(
                Paragraph(safe_line, question_style)
            )

    document.build(elements)

    pdf_buffer.seek(0)

    return pdf_buffer


# ==========================================
# ENCRYPT PAPER
# ==========================================

@app.post("/encrypt-paper")
def encrypt_paper():

    temp_file = ENCRYPTED_DIR / "questions.tmp"

    try:

        logger.info("Starting encryption.")

        # Check input file
        if not INPUT_FILE.exists():
            raise HTTPException(
                status_code=404,
                detail="questions.txt not found."
            )

        # Prevent accidental overwriting
        if ENCRYPTED_FILE.exists():
            raise HTTPException(
                status_code=409,
                detail="Encrypted paper already exists."
            )

        # Read complete TXT file
        original_data = INPUT_FILE.read_bytes()

        if not original_data:
            raise HTTPException(
                status_code=400,
                detail="questions.txt is empty."
            )

        # Validate that content is UTF-8 text
        original_data.decode("utf-8")

        master_key = get_master_key()

        # Encrypt entire file
        encrypted_data = encrypt_data(
            original_data,
            master_key
        )

        # Write encrypted file temporarily
        temp_file.write_bytes(encrypted_data)

        # Verify the saved encrypted file
        saved_encrypted_data = temp_file.read_bytes()

        verified_data = decrypt_data(
            saved_encrypted_data,
            master_key
        )

        if verified_data != original_data:
            raise RuntimeError(
                "Encryption verification failed."
            )

        # Rename temporary file to final encrypted file
        temp_file.replace(ENCRYPTED_FILE)

        # Delete original TXT only after successful verification
        INPUT_FILE.unlink()

        logger.info("Encryption completed successfully.")

        return {
            "status": "success",
            "message": "Question paper encrypted successfully.",
            "encrypted_file": "questions.enc",
            "original_file_deleted": True
        }

    except HTTPException:
        raise

    except Exception as error:

        logger.exception("Encryption failed.")

        if temp_file.exists():
            temp_file.unlink()

        raise HTTPException(
            status_code=500,
            detail=str(error)
        )


# ==========================================
# DECRYPT PAPER AND GENERATE PDF
# ==========================================
class DecryptRequest(BaseModel):
    encryption_key: str
    
@app.post("/decrypt-paper")
def decrypt_paper(request: DecryptRequest):

    try:
        logger.info("Decryption request received.")

        if not verify_release_time():
            raise HTTPException(
                status_code=403,
                detail="Decryption is available only during the scheduled release window."
            )

        # STEP 1: Check encrypted file
        if not ENCRYPTED_FILE.exists():
            raise HTTPException(
                status_code=404,
                detail="Encrypted paper not found."
            )

        # STEP 2: Read encryption key
        try:
            master_key = base64.b64decode(
                request.encryption_key,
                validate=True
            )
        except Exception:
            raise HTTPException(
                status_code=401,
                detail="Invalid encryption key."
            )

        # STEP 3: Validate key length
        if len(master_key) != 32:
            raise HTTPException(
                status_code=401,
                detail="Incorrect encryption key."
            )

        # STEP 4: Read encrypted paper
        encrypted_data = ENCRYPTED_FILE.read_bytes()

        # STEP 5: Authenticate and decrypt
        try:
            decrypted_data = decrypt_data(
                encrypted_data,
                master_key
            )

        except Exception:
            raise HTTPException(
                status_code=401,
                detail="Incorrect key or corrupted encrypted paper."
            )

        # STEP 6: Generate PDF in memory
        pdf_buffer = convert_text_to_pdf(
            decrypted_data
        )

        # STEP 7: Save decrypted TXT
        decrypted_txt = BASE_DIR / "questions.txt"

        decrypted_txt.write_bytes(decrypted_data)

        # STEP 8: Save generated PDF
        pdf_path = BASE_DIR / "GHOST_PAPER.pdf"

        pdf_path.write_bytes(pdf_buffer.getvalue())

        # STEP 9: Prepare PDF for browser download
        pdf_buffer.seek(0)

        logger.info("Decryption successful.")
        logger.info("TXT and PDF files created.")

        return StreamingResponse(
            pdf_buffer,
            media_type="application/pdf",
            headers={
                "Content-Disposition":
                'attachment; filename="GHOST_PAPER.pdf"'
            }
        )

    except HTTPException:
        raise

    except Exception:
        logger.exception("Decryption failed.")

        raise HTTPException(
            status_code=500,
            detail="Unable to complete decryption."
        )

# ==========================================
# HOME
# ==========================================

@app.get("/")
def home():

    return {
        "project": "GHOST PAPER",
        "status": "Running",
        "endpoints": [
            "/encrypt-paper",
            "/decrypt-paper",
            "/docs"
        ]
    }