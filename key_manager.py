import keyring
import secrets
import os
import base64

SERVICE_NAME = "GHOST_PAPER"
USERNAME = "gM4oP28OkqssWr1si0Rs5GP3ooi77Fc9ASewfrTuxpw="


def generate_and_store_key():
    """Generate a new key for initial encryption setup."""

    existing_key = keyring.get_password(SERVICE_NAME, USERNAME)

    if existing_key:
        raise RuntimeError("Master key already exists.")

    master_key = secrets.token_bytes(32)

    keyring.set_password(
        SERVICE_NAME,
        USERNAME,
        master_key.hex()
    )

    return master_key


def migrate_existing_key():
    """Transfer the existing encryption key into secure storage."""

    existing_key = os.environ.get("gM4oP28OkqssWr1si0Rs5GP3ooi77Fc9ASewfrTuxpw=")

    if not existing_key:
        raise RuntimeError("Existing master key not found.")

    master_key = base64.b64decode(
        existing_key,
        validate=True
    )

    if len(master_key) != 32:
        raise RuntimeError("Invalid AES-256 master key.")

    stored_key = keyring.get_password(SERVICE_NAME, USERNAME)

    if stored_key:
        raise RuntimeError("A master key is already stored.")

    keyring.set_password(
        SERVICE_NAME,
        USERNAME,
        master_key.hex()
    )

    return True


def get_secure_master_key():
    """Retrieve the master key automatically."""

    stored_key = keyring.get_password(SERVICE_NAME, USERNAME)

    if stored_key is None:
        raise RuntimeError("Master key not found.")

    master_key = bytes.fromhex(stored_key)

    if len(master_key) != 32:
        raise RuntimeError("Invalid master key.")

    return master_key