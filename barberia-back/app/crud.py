"""
CRUD completo para el sistema de Barbería JCR
"""

from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import date, time, datetime, timedelta
from typing import List, Optional
from . import models, schemas
from .utils.password import get_password_hash


# ===========================
# CRUD DE USUARIOS
# ===========================
def get_user_by_identificacion(db: Session, identificacion: str):
    return db.query(models.User).filter(models.User.identificacion == identificacion).first()


def get_user(db: Session, user_id: int):
    return db.query(models.User).filter(models.User.id == user_id).first()


def get_user_by_email(db: Session, email: str):
    return db.query(models.User).filter(models.User.email == email).first()


def get_users(db: Session, skip: int = 0, limit: int = 100):
    return db.query(models.User).offset(skip).limit(limit).all()


def create_user(db: Session, user: schemas.UserCreate):
    hashed = get_password_hash(user.contrasena)
    db_user = models.User(
        identificacion=user.identificacion,
        nombres=user.nombres,
        apellidos=user.apellidos,
        fecha_nacimiento=user.fecha_nacimiento,
        municipio=user.municipio,
        contrasena=hashed,
        rol=user.rol or models.RolEnum.CLIENTE,
        email=user.email
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user


def update_user(db: Session, user_id: int, user_update: schemas.UserUpdate):
    db_user = get_user(db, user_id)
    if not db_user:
        return None
    for field, value in user_update.dict(exclude_unset=True).items():
        setattr(db_user, field, value)
    db.commit()
    db.refresh(db_user)
    return db_user


def delete_user(db: Session, user_id: int):
    db_user = get_user(db, user_id)
    if not db_user:
        return None
    db.delete(db_user)
    db.commit()
    return db_user


# ===========================
# CRUD DE BARBERÍAS
# ===========================
def get_barberia(db: Session, barberia_id: int):
    return db.query(models.Barberia).filter(models.Barberia.id == barberia_id).first()


def get_barberias(db: Session, skip: int = 0, limit: int = 100, estado: Optional[str] = None):
    query = db.query(models.Barberia)
    if estado:
        query = query.filter(models.Barberia.estado == estado)
    return query.offset(skip).limit(limit).all()


def get_barberias_con_servicios(db: Session):
    """Obtiene barberías con sus servicios activos"""
    barberias = db.query(models.Barberia).filter(
        models.Barberia.estado == models.EstadoBarberiaEnum.ACTIVA
    ).all()
    
    result = []
    for barberia in barberias:
        servicios = db.query(models.Servicio).filter(
            models.Servicio.barberia_id == barberia.id,
            models.Servicio.estado == models.EstadoServicioEnum.ACTIVO
        ).all()
        
        barberia_dict = {
            "id": barberia.id,
            "nombre_comercial": barberia.nombre_comercial,
            "descripcion": barberia.descripcion,
            "telefono": barberia.telefono,
            "direccion": barberia.direccion,
            "latitud": float(barberia.latitud) if barberia.latitud else None,
            "longitud": float(barberia.longitud) if barberia.longitud else None,
            "horario_apertura": str(barberia.horario_apertura) if barberia.horario_apertura else None,
            "horario_cierre": str(barberia.horario_cierre) if barberia.horario_cierre else None,
            "estado": barberia.estado.value,
            "calificacion_promedio": float(barberia.calificacion_promedio),
            "total_resenas": barberia.total_resenas,
            "barbero_nombres": barberia.barbero.nombres,
            "barbero_apellidos": barberia.barbero.apellidos,
            "total_servicios": len(servicios),
            "servicios": [
                {
                    "id": s.id,
                    "nombre": s.nombre,
                    "descripcion": s.descripcion,
                    "precio": float(s.precio),
                    "duracion_minutos": s.duracion_minutos,
                    "foto": s.foto
                } for s in servicios
            ]
        }
        result.append(barberia_dict)
    
    return result


def create_barberia(db: Session, barberia: schemas.BarberiaCreate):
    db_barberia = models.Barberia(**barberia.dict())
    db.add(db_barberia)
    db.commit()
    db.refresh(db_barberia)
    return db_barberia


def update_barberia(db: Session, barberia_id: int, barberia_update: schemas.BarberiaUpdate):
    db_barberia = get_barberia(db, barberia_id)
    if not db_barberia:
        return None
    for field, value in barberia_update.dict(exclude_unset=True).items():
        setattr(db_barberia, field, value)
    db.commit()
    db.refresh(db_barberia)
    return db_barberia


def delete_barberia(db: Session, barberia_id: int):
    db_barberia = get_barberia(db, barberia_id)
    if not db_barberia:
        return None
    db.delete(db_barberia)
    db.commit()
    return db_barberia


# ===========================
# CRUD DE SERVICIOS
# ===========================
def get_servicio(db: Session, servicio_id: int):
    return db.query(models.Servicio).filter(models.Servicio.id == servicio_id).first()


def get_servicios_por_barberia(db: Session, barberia_id: int):
    return db.query(models.Servicio).filter(
        models.Servicio.barberia_id == barberia_id,
        models.Servicio.estado == models.EstadoServicioEnum.ACTIVO
    ).all()


def create_servicio(db: Session, servicio: schemas.ServicioCreate):
    db_servicio = models.Servicio(**servicio.dict())
    db.add(db_servicio)
    db.commit()
    db.refresh(db_servicio)
    return db_servicio


# ===========================
# CRUD DE CITAS
# ===========================
def get_cita(db: Session, cita_id: int):
    return db.query(models.Cita).filter(models.Cita.id == cita_id).first()


def get_citas(db: Session, skip: int = 0, limit: int = 100):
    """Obtiene todas las citas con información completa"""
    citas = db.query(models.Cita).offset(skip).limit(limit).all()
    
    result = []
    for cita in citas:
        servicio = db.query(models.Servicio).filter(models.Servicio.id == cita.servicio_id).first()
        
        cita_dict = {
            "id": cita.id,
            "cliente_id": cita.cliente_id,
            "barberia_id": cita.barberia_id,
            "servicio_id": cita.servicio_id,
            "fecha_cita": str(cita.fecha_cita),
            "hora_inicio": str(cita.hora_inicio),
            "hora_fin": str(cita.hora_fin) if cita.hora_fin else None,
            "estado": cita.estado.value,
            "notas_cliente": cita.notas_cliente,
            "notas_barbero": cita.notas_barbero,
            "precio_total": float(cita.precio_total),
            "fecha_creacion": str(cita.fecha_creacion),
            "cliente_nombre": f"{cita.cliente.nombres} {cita.cliente.apellidos}",
            "barberia_nombre": cita.barberia.nombre_comercial,
            "servicio_nombre": servicio.nombre if servicio else "Servicio eliminado",
            "duracion_minutos": servicio.duracion_minutos if servicio else 0
        }
        result.append(cita_dict)
    
    return result


def create_cita(db: Session, cita: schemas.CitaCreate):
    # Obtener el servicio para calcular hora_fin y precio
    servicio = get_servicio(db, cita.servicio_id)
    if not servicio:
        return None
    
    # Calcular hora_fin
    hora_inicio = datetime.strptime(cita.hora_inicio, "%H:%M").time()
    hora_fin = (datetime.combine(date.today(), hora_inicio) + 
                timedelta(minutes=servicio.duracion_minutos)).time()
    
    db_cita = models.Cita(
        cliente_id=cita.cliente_id,
        barberia_id=cita.barberia_id,
        servicio_id=cita.servicio_id,
        fecha_cita=cita.fecha_cita,
        hora_inicio=hora_inicio,
        hora_fin=hora_fin,
        notas_cliente=cita.notas_cliente,
        precio_total=servicio.precio
    )
    db.add(db_cita)
    db.commit()
    db.refresh(db_cita)
    return db_cita


def update_cita(db: Session, cita_id: int, cita_update: schemas.CitaUpdate):
    db_cita = get_cita(db, cita_id)
    if not db_cita:
        return None
    for field, value in cita_update.dict(exclude_unset=True).items():
        setattr(db_cita, field, value)
    db.commit()
    db.refresh(db_cita)
    return db_cita
