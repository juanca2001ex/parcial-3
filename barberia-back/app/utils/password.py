import bcrypt

def get_password_hash(password: str) -> str:
    print("Hashing password:", password)
    # bcrypt trabaja con bytes
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password.encode("utf-8"), salt)
    # devolvemos el hash como string para guardar en la BD
    return hashed.decode("utf-8")

def verify_password(plain_password: str, hashed_password: str) -> bool:
    # ambos deben estar en bytes
    plain_password_bytes = plain_password.encode("utf-8")
    hashed_password_bytes = hashed_password.encode("utf-8")
    return bcrypt.checkpw(plain_password_bytes, hashed_password_bytes)
