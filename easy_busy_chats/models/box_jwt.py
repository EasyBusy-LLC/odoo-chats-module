import base64
import hashlib
import hmac
import json
import time


class BoxJwt:
    @staticmethod
    def _base64url(data):
        return base64.urlsafe_b64encode(data).rstrip(b'=').decode('ascii')

    @classmethod
    def sign(cls, email, secret, ttl_seconds):
        header = cls._base64url(json.dumps({"typ": "JWT", "alg": "HS256"}).encode('utf-8'))
        payload = cls._base64url(json.dumps({
            "email": email,
            "exp": int(time.time()) + ttl_seconds,
        }).encode('utf-8'))
        unsigned_token = f"{header}.{payload}"
        signature = hmac.new(secret.encode('utf-8'), unsigned_token.encode('ascii'), hashlib.sha256).digest()
        return f"{unsigned_token}.{cls._base64url(signature)}"
