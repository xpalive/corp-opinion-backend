import base64

from cryptography.hazmat.primitives import padding
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes


class AESUtils:
    """AES-ECB 对称加密工具（PKCS7 填充，密文 Base64 编码）"""

    BLOCK_SIZE = 128

    @classmethod
    def _validate_key(cls, key: str) -> bytes:
        key_bytes = key.encode("utf-8")
        if len(key_bytes) not in (16, 24, 32):
            raise ValueError("AES 密钥长度必须为 16/24/32 字节")
        return key_bytes

    @classmethod
    def encrypt(cls, plaintext: str, key: str) -> str:
        key_bytes = cls._validate_key(key)
        padder = padding.PKCS7(cls.BLOCK_SIZE).padder()
        padded = padder.update(plaintext.encode("utf-8")) + padder.finalize()
        encryptor = Cipher(algorithms.AES(key_bytes), modes.ECB()).encryptor()
        encrypted = encryptor.update(padded) + encryptor.finalize()
        return base64.b64encode(encrypted).decode("ascii")

    @classmethod
    def decrypt(cls, ciphertext: str, key: str) -> str:
        key_bytes = cls._validate_key(key)
        try:
            data = base64.b64decode(ciphertext)
            decryptor = Cipher(algorithms.AES(key_bytes), modes.ECB()).decryptor()
            padded = decryptor.update(data) + decryptor.finalize()
            unpadder = padding.PKCS7(cls.BLOCK_SIZE).unpadder()
            plaintext = unpadder.update(padded) + unpadder.finalize()
            return plaintext.decode("utf-8")
        except Exception as e:
            raise ValueError("AES 解密失败") from e
