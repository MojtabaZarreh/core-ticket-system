from datetime import datetime, timedelta, timezone
import jwt
from core.config import settings
from passlib.hash import pbkdf2_sha256


def hash_password(password: str) -> str:
    return pbkdf2_sha256.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pbkdf2_sha256.verify(plain_password, hashed_password)

def create_access_token(data: dict) -> str:
    to_encode = data.copy()
    exp_time = datetime.now(timezone.utc) + timedelta(minutes=30)
    to_encode.update({"exp": exp_time})
    
    encoded_jwt = jwt.encode(
        to_encode,
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM
    )
    
    return encoded_jwt

def decode_access_token(token: str) -> dict:
    payload = jwt.decode(
        token,
        settings.SECRET_KEY,
        algorithms=[settings.ALGORITHM]
    )
    
    return payload




# data = {
#     "sub": "mojtaba",
#     "user_id": 1,
#     "role": "admin"
# }
# token = create_access_token(data=data)
# print(token)
# print(decode_access_token(token))
