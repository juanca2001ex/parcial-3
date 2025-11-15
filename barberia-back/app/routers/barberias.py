from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from .. import schemas, crud
from ..database import get_db
from ..auth import get_current_user, require_role
from ..models import RolEnum

router = APIRouter(prefix="/api/barberias", tags=["Barberías"])


@router.get("/", response_model=List[dict])
def listar_barberias(db: Session = Depends(get_db)):
    """Lista todas las barberías activas con sus servicios"""
    return crud.get_barberias_con_servicios(db)


@router.get("/{barberia_id}", response_model=schemas.BarberiaOut)
def obtener_barberia(barberia_id: int, db: Session = Depends(get_db)):
    """Obtiene una barbería específica"""
    barberia = crud.get_barberia(db, barberia_id)
    if not barberia:
        raise HTTPException(status_code=404, detail="Barbería no encontrada")
    
    # Obtener servicios
    servicios = crud.get_servicios_por_barberia(db, barberia_id)
    
    return {
        **barberia.__dict__,
        "barbero_nombres": barberia.barbero.nombres,
        "barbero_apellidos": barberia.barbero.apellidos,
        "total_servicios": len(servicios),
        "servicios": servicios
    }


@router.post("/", response_model=schemas.BarberiaOut, status_code=status.HTTP_201_CREATED)
def crear_barberia(
    barberia: schemas.BarberiaCreate,
    db: Session = Depends(get_db),
    current_user=Depends(require_role([RolEnum.BARBERO, RolEnum.ADMIN]))
):
    """Crea una nueva barbería"""
    return crud.create_barberia(db, barberia)


@router.put("/{barberia_id}", response_model=schemas.BarberiaOut)
def actualizar_barberia(
    barberia_id: int,
    barberia_update: schemas.BarberiaUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(require_role([RolEnum.BARBERO, RolEnum.ADMIN]))
):
    """Actualiza una barbería existente"""
    barberia = crud.update_barberia(db, barberia_id, barberia_update)
    if not barberia:
        raise HTTPException(status_code=404, detail="Barbería no encontrada")
    return barberia


@router.delete("/{barberia_id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_barberia(
    barberia_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(require_role([RolEnum.ADMIN]))
):
    """Elimina una barbería"""
    barberia = crud.delete_barberia(db, barberia_id)
    if not barberia:
        raise HTTPException(status_code=404, detail="Barbería no encontrada")
    return None
