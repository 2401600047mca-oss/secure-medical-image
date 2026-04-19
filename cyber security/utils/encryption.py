from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes # type: ignore
from cryptography.hazmat.primitives import padding # type: ignore
from cryptography.hazmat.backends import default_backend # type: ignore
import os
import base64

class AESCipher:
    def __init__(self, key):
        self.backend = default_backend()
        # Ensure key is valid bytes
        if isinstance(key, str):
            key = key.encode()
        
        # Hash key to get 32 bytes for AES-256
        import hashlib
        self.key = hashlib.sha256(key).digest()

    def encrypt(self, data):
        """Encrypts bytes data using AES-256-CBC with PKCS7 padding."""
        iv = os.urandom(16)
        cipher = Cipher(algorithms.AES(self.key), modes.CBC(iv), backend=self.backend)
        encryptor = cipher.encryptor()
        
        padder = padding.PKCS7(128).padder()
        padded_data = padder.update(data) + padder.finalize()
        
        ct = encryptor.update(padded_data) + encryptor.finalize()
        return base64.b64encode(iv + ct)

    def decrypt(self, enc_data):
        """Decrypts base64 encoded string back to bytes."""
        try:
            enc_data = base64.b64decode(enc_data)
            iv = enc_data[:16] # type: ignore
            ct = enc_data[16:] # type: ignore
            
            cipher = Cipher(algorithms.AES(self.key), modes.CBC(iv), backend=self.backend)
            decryptor = cipher.decryptor()
            
            padded_data = decryptor.update(ct) + decryptor.finalize()
            
            unpadder = padding.PKCS7(128).unpadder()
            data = unpadder.update(padded_data) + unpadder.finalize()
            return data
        except Exception as e:
            print(f"Decryption error: {e}")
            return None
