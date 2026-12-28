import base64

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa


class RSAUtils:
    """RSA 非对称加密工具（密文 Base64 编码）"""

    @classmethod
    def generate_key_pair(cls, key_size: int = 2048) -> tuple[str, str]:
        """生成密钥对，返回 (私钥 PEM, 公钥 PEM)"""
        private_key = rsa.generate_private_key(
            public_exponent=65537, key_size=key_size
        )
        private_pem = private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption(),
        ).decode("ascii")
        public_pem = private_key.public_key().public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo,
        ).decode("ascii")
        return private_pem, public_pem

    @staticmethod
    def _oaep_padding():
        return padding.OAEP(
            mgf=padding.MGF1(algorithm=hashes.SHA256()),
            algorithm=hashes.SHA256(),
            label=None,
        )

    @staticmethod
    def _load_public_key(public_key: str):
        return serialization.load_pem_public_key(public_key.encode("utf-8"))

    @staticmethod
    def _load_private_key(private_key: str):
        return serialization.load_pem_private_key(
            private_key.encode("utf-8"), password=None
        )

    @classmethod
    def encrypt(cls, plaintext: str, public_key: str) -> str:
        """OAEP + SHA-256 加密"""
        pub_key = cls._load_public_key(public_key)
        encrypted = pub_key.encrypt(
            plaintext.encode("utf-8"), cls._oaep_padding()
        )
        return base64.b64encode(encrypted).decode("ascii")

    @classmethod
    def decrypt(cls, ciphertext: str, private_key: str) -> str:
        """OAEP + SHA-256 解密"""
        private_key_obj = cls._load_private_key(private_key)
        try:
            decrypted = private_key_obj.decrypt(
                base64.b64decode(ciphertext), cls._oaep_padding()
            )
            return decrypted.decode("utf-8")
        except Exception as e:
            raise ValueError("RSA 解密失败") from e

    @classmethod
    def encrypt_pkcs1v15(cls, plaintext: str, public_key: str) -> str:
        """PKCS1 v1.5 加密，兼容 Java 默认 RSA 实现"""
        pub_key = cls._load_public_key(public_key)
        encrypted = pub_key.encrypt(
            plaintext.encode("utf-8"), padding.PKCS1v15()
        )
        return base64.b64encode(encrypted).decode("ascii")

    @classmethod
    def decrypt_pkcs1v15(cls, ciphertext: str, private_key: str) -> str:
        """PKCS1 v1.5 解密，兼容 Java 默认 RSA 实现"""
        private_key_obj = cls._load_private_key(private_key)
        try:
            decrypted = private_key_obj.decrypt(
                base64.b64decode(ciphertext), padding.PKCS1v15()
            )
            return decrypted.decode("utf-8")
        except Exception as e:
            raise ValueError("RSA 解密失败") from e
