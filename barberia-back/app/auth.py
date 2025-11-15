from datetime import datetime, timedelta
from typing import Optional
from jose import JWTError, jwt
from . import schemas, crud
from .utils.password import verify_password
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from .database import get_db
from .models import RolEnum
# Secret key — en producción guardarlo seguro (env var)
SECRET_KEY = "cambia_esto_por_una_clave_muy_larga_y_segura"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24 * 7  # por ejemplo 7 días

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login")

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def authenticate_user(db: Session, identificacion: str, password: str):
    user = crud.get_user_by_identificacion(db, identificacion)
    if not user:
        return False
    if not verify_password(password, user.contrasena):
        return False
    return user

def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="No se pudo validar las credenciales",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        identificacion: str = payload.get("sub")
        if identificacion is None:
            raise credentials_exception
        token_data = schemas.TokenData(identificacion=identificacion)
    except JWTError:
        raise credentials_exception
    user = crud.get_user_by_identificacion(db, token_data.identificacion)
    if user is None:
        raise credentials_exception
    return user

def require_role(required_roles: list[RolEnum]):
    def role_dependency(current_user = Depends(get_current_user)):
        if current_user.rol not in required_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"No tienes permisos. Rol requerido: {required_roles}"
            )
        return current_user
    return role_dependency