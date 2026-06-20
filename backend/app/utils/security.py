import hashlib
from passlib.context import CryptContext


pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def _prehash_password(password: str) -> str:
    """
    bcrypt only accepts up to 72 bytes.
    SHA-256 converts any password length into a fixed-size string before bcrypt.
    """
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def hash_password(password: str) -> str:
    prehashed_password = _prehash_password(password)

    print("RAW PASSWORD BYTES:", len(password.encode("utf-8")))
    print("PREHASHED PASSWORD BYTES:", len(prehashed_password.encode("utf-8")))

    return pwd_context.hash(prehashed_password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    prehashed_password = _prehash_password(plain_password)
    return pwd_context.verify(prehashed_password, hashed_password)