import hashlib
import base64
import json

from Crypto.Cipher import AES
from Crypto.Util.Padding import unpad


def verify_signature(
    timestamp: str,
    nonce: str,
    body: bytes,
    encrypt_key: str,
    header_signature: str,
) -> bool:
    sign_str = f"{timestamp}{nonce}{encrypt_key}".encode() + body
    computed = hashlib.sha256(sign_str).hexdigest().lower()
    return computed == header_signature.lower()


def decrypt_event(encrypt_key: str, encrypted_text: str) -> dict:
    key = hashlib.sha256(encrypt_key.encode()).digest()
    raw = base64.b64decode(encrypted_text)
    iv = raw[:16]
    ciphertext = raw[16:]
    cipher = AES.new(key, AES.MODE_CBC, iv)
    plaintext = unpad(cipher.decrypt(ciphertext), AES.block_size)
    return json.loads(plaintext)
