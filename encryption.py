import os
from cryptography.hazmat.primitives.ciphers.aead import AESGCM


MAGIC = b"GHOST01!"


def validate_master_key(master_key):
    if not isinstance(master_key, bytes) or len(master_key) != 32:
        raise ValueError("Master key must be exactly 32 bytes.")


# ==========================================
# ENCRYPTION
# ==========================================

def encrypt_data(plain_data, master_key):

    validate_master_key(master_key)

    # Generate random AES-256 data encryption key
    data_key = AESGCM.generate_key(bit_length=256)

    # Generate unique random nonces
    data_nonce = os.urandom(12)
    key_nonce = os.urandom(12)

    # Encrypt original TXT content
    data_aes = AESGCM(data_key)

    encrypted_data = data_aes.encrypt(
        data_nonce,
        plain_data,
        MAGIC
    )

    # Encrypt the data key using master key
    key_aes = AESGCM(master_key)

    protected_key = key_aes.encrypt(
        key_nonce,
        data_key,
        MAGIC
    )

    # Combine all encrypted components
    encrypted_package = (
        MAGIC
        + key_nonce
        + protected_key
        + data_nonce
        + encrypted_data
    )

    return encrypted_package


# ==========================================
# DECRYPTION
# ==========================================

def decrypt_data(encrypted_package, master_key):

    validate_master_key(master_key)

    if len(encrypted_package) < 96:
        raise ValueError("Invalid encrypted package.")

    if encrypted_package[:8] != MAGIC:
        raise ValueError("Invalid GHOST PAPER file.")

    # Extract components
    key_nonce = encrypted_package[8:20]

    protected_key = encrypted_package[20:68]

    data_nonce = encrypted_package[68:80]

    encrypted_data = encrypted_package[80:]

    # Decrypt the protected data key
    key_aes = AESGCM(master_key)

    data_key = key_aes.decrypt(
        key_nonce,
        protected_key,
        MAGIC
    )

    # Decrypt original content
    data_aes = AESGCM(data_key)

    plain_data = data_aes.decrypt(
        data_nonce,
        encrypted_data,
        MAGIC
    )

    return plain_data