from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from .. import schemas, crud
from ..database import get_db
from ..auth import get_current_user, require_role
from ..models import RolEnum

router = APIRouter(prefix="/users", tags=["users"])

# Solo ADMIN puede ver todos los usuarios
@router.get("/", response_model=List[schemas.UserOut])
def read_users(db: Session = Depends(get_db), current_user=Depends(require_role([RolEnum.ADMIN]))):
    return crud.get_users(db)

# Cualquier usuario autenticado puede ver su propio perfil
@router.get("/me", response_model=schemas.UserOut)
def read_me(current_user=Depends(get_current_user)):
    return current_user

# Solo ADMIN puede obtener, actualizar o eliminar a otros usuarios
@router.get("/{user_id}", response_model=schemas.UserOut)
def read_user(user_id: int, db: Session = Depends(get_db), current_user=Depends(require_role([RolEnum.ADMIN]))):
    db_user = crud.get_user(db, user_id)
    if not db_user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    return db_user

@router.put("/{user_id}", response_model=schemas.UserOut)
def update_user(user_id: int, user_update: schemas.UserUpdate, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    db_user = crud.update_user(db, user_id, user_update)
    if not db_user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    return db_user

@router.delete("/{user_id}", response_model=schemas.UserOut)
def delete_user(user_id: int, db: Session = Depends(get_db), current_user=Depends(require_role([RolEnum.ADMIN]))):
    deleted = crud.delete_user(db, user_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    return deleted
