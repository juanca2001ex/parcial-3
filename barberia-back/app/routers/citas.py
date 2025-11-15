from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import date, datetime, timedelta, time as dt_time
import logging

from ..database import get_db
from ..schemas import CitaCreate, CitaUpdate, CitaOut, EstadoCita
from ..auth import get_current_user

router = APIRouter(prefix="/api/citas", tags=["Citas"])
logger = logging.getLogger(__name__)

# ============= FUNCIONES AUXILIARES =============

def verificar_disponibilidad(
    db: Session,
    barberia_id: int,
    fecha: date,
    hora_inicio: str,
    hora_fin: str
) -> bool:
    """Verifica si un horario está disponible"""
    query = """
    SELECT COUNT(*) FROM citas
    WHERE barberia_id = :barberia_id
    AND fecha_cita = :fecha
    AND estado NOT IN ('CANCELADA', 'NO_ASISTIO')
    AND (
        (hora_inicio < :hora_fin AND hora_fin > :hora_inicio)
    )
    """
    
    result = db.execute(query, {
        "barberia_id": barberia_id,
        "fecha": fecha,
        "hora_inicio": hora_inicio,
        "hora_fin": hora_fin
    }).fetchone()
    
    return result[0] == 0

def calcular_hora_fin(hora_inicio_str: str, duracion_minutos: int) -> str:
    """Calcula la hora de fin sumando la duración"""
    try:
        # Parsear hora_inicio
        hora_inicio = datetime.strptime(hora_inicio_str, "%H:%M:%S").time()
    except ValueError:
        hora_inicio = datetime.strptime(hora_inicio_str, "%H:%M").time()
    
    # Combinar con fecha para poder sumar
    hora_inicio_dt = datetime.combine(date.today(), hora_inicio)
    hora_fin_dt = hora_inicio_dt + timedelta(minutes=duracion_minutos)
    
    return hora_fin_dt.strftime("%H:%M:%S")

# ============= ENDPOINTS =============

@router.post("/", status_code=status.HTTP_201_CREATED)
async def crear_cita(
    cita: CitaCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Crea una nueva cita"""
    try:
        # Verificar que el usuario sea el cliente o admin
        if current_user["id"] != cita.cliente_id and current_user["rol"] != "ADMIN":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No tienes permisos para crear esta cita"
            )
        
        # Obtener información del servicio
        servicio = db.execute(
            "SELECT duracion_minutos, precio FROM servicios WHERE id = :servicio_id",
            {"servicio_id": cita.servicio_id}
        ).fetchone()
        
        if not servicio:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Servicio no encontrado"
            )
        
        duracion_minutos = servicio[0]
        precio = servicio[1]
        
        # Calcular hora_fin
        hora_fin = calcular_hora_fin(cita.hora_inicio, duracion_minutos)
        
        # Verificar disponibilidad
        if not verificar_disponibilidad(db, cita.barberia_id, cita.fecha_cita, 
                                       cita.hora_inicio, hora_fin):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El horario seleccionado no está disponible"
            )
        
        # Insertar cita
        query = """
        INSERT INTO citas 
        (cliente_id, barberia_id, servicio_id, fecha_cita, hora_inicio, 
         hora_fin, estado, notas_cliente, precio_total)
        VALUES 
        (:cliente_id, :barberia_id, :servicio_id, :fecha_cita, :hora_inicio, 
         :hora_fin, 'PENDIENTE', :notas_cliente, :precio_total)
        """
        
        db.execute(query, {
            "cliente_id": cita.cliente_id,
            "barberia_id": cita.barberia_id,
            "servicio_id": cita.servicio_id,
            "fecha_cita": cita.fecha_cita,
            "hora_inicio": cita.hora_inicio,
            "hora_fin": hora_fin,
            "notas_cliente": cita.notas_cliente,
            "precio_total": precio
        })
        
        db.commit()
        
        # Obtener el ID de la cita creada
        cita_id = db.execute("SELECT LAST_INSERT_ID()").fetchone()[0]
        
        # Obtener la cita completa
        cita_creada = obtener_cita_completa(db, cita_id)
        
        return {
            "success": True,
            "message": "Cita creada exitosamente",
            "data": cita_creada
        }
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Error al crear cita: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al crear la cita: {str(e)}"
        )

def obtener_cita_completa(db: Session, cita_id: int):
    """Obtiene una cita con toda su información relacionada"""
    query = """
    SELECT 
        c.id,
        c.cliente_id,
        c.barberia_id,
        c.servicio_id,
        c.fecha_cita,
        c.hora_inicio,
        c.hora_fin,
        c.estado,
        c.notas_cliente,
        c.notas_barbero,
        c.precio_total,
        c.fecha_creacion,
        CONCAT(u.nombres, ' ', u.apellidos) as cliente_nombre,
        b.nombre_comercial as barberia_nombre,
        s.nombre as servicio_nombre,
        s.duracion_minutos
    FROM citas c
    INNER JOIN users u ON c.cliente_id = u.id
    INNER JOIN barberias b ON c.barberia_id = b.id
    INNER JOIN servicios s ON c.servicio_id = s.id
    WHERE c.id = :cita_id
    """
    
    result = db.execute(query, {"cita_id": cita_id}).fetchone()
    
    if result:
        return {
            "id": result[0],
            "cliente_id": result[1],
            "barberia_id": result[2],
            "servicio_id": result[3],
            "fecha_cita": str(result[4]),
            "hora_inicio": str(result[5]),
            "hora_fin": str(result[6]),
            "estado": result[7],
            "notas_cliente": result[8],
            "notas_barbero": result[9],
            "precio_total": float(result[10]),
            "fecha_creacion": str(result[11]),
            "cliente_nombre": result[12],
            "barberia_nombre": result[13],
            "servicio_nombre": result[14],
            "duracion_minutos": result[15]
        }
    return None

@router.get("/usuario/{usuario_id}")
async def obtener_citas_usuario(
    usuario_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Obtiene todas las citas de un usuario"""
    try:
        # Verificar permisos
        if current_user["id"] != usuario_id and current_user["rol"] != "ADMIN":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No tienes permisos para ver estas citas"
            )
        
        query = """
        SELECT 
            c.id,
            c.cliente_id,
            c.barberia_id,
            c.servicio_id,
            c.fecha_cita,
            c.hora_inicio,
            c.hora_fin,
            c.estado,
            c.notas_cliente,
            c.notas_barbero,
            c.precio_total,
            c.fecha_creacion,
            CONCAT(u.nombres, ' ', u.apellidos) as cliente_nombre,
            b.nombre_comercial as barberia_nombre,
            s.nombre as servicio_nombre,
            s.duracion_minutos
        FROM citas c
        INNER JOIN users u ON c.cliente_id = u.id
        INNER JOIN barberias b ON c.barberia_id = b.id
        INNER JOIN servicios s ON c.servicio_id = s.id
        WHERE c.cliente_id = :usuario_id
        ORDER BY c.fecha_cita DESC, c.hora_inicio DESC
        LIMIT 50
        """
        
        results = db.execute(query, {"usuario_id": usuario_id}).fetchall()
        
        citas = []
        for r in results:
            citas.append({
                "id": r[0],
                "cliente_id": r[1],
                "barberia_id": r[2],
                "servicio_id": r[3],
                "fecha_cita": str(r[4]),
                "hora_inicio": str(r[5]),
                "hora_fin": str(r[6]),
                "estado": r[7],
                "notas_cliente": r[8],
                "notas_barbero": r[9],
                "precio_total": float(r[10]),
                "fecha_creacion": str(r[11]),
                "cliente_nombre": r[12],
                "barberia_nombre": r[13],
                "servicio_nombre": r[14],
                "duracion_minutos": r[15]
            })
        
        return {
            "success": True,
            "data": citas,
            "total": len(citas)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error al obtener citas: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al obtener las citas"
        )

@router.get("/barberia/{barberia_id}")
async def obtener_citas_barberia(
    barberia_id: int,
    fecha: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Obtiene las citas de una barbería"""
    try:
        # Verificar permisos
        if current_user["rol"] not in ["ADMIN", "BARBERO"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No tienes permisos para ver estas citas"
            )
        
        query = """
        SELECT 
            c.id,
            c.cliente_id,
            c.barberia_id,
            c.servicio_id,
            c.fecha_cita,
            c.hora_inicio,
            c.hora_fin,
            c.estado,
            c.notas_cliente,
            c.notas_barbero,
            c.precio_total,
            c.fecha_creacion,
            CONCAT(u.nombres, ' ', u.apellidos) as cliente_nombre,
            u.email as cliente_email,
            b.nombre_comercial as barberia_nombre,
            s.nombre as servicio_nombre,
            s.duracion_minutos
        FROM citas c
        INNER JOIN users u ON c.cliente_id = u.id
        INNER JOIN barberias b ON c.barberia_id = b.id
        INNER JOIN servicios s ON c.servicio_id = s.id
        WHERE c.barberia_id = :barberia_id
        """
        
        params = {"barberia_id": barberia_id}
        
        if fecha:
            query += " AND c.fecha_cita = :fecha"
            params["fecha"] = fecha
        
        query += " ORDER BY c.fecha_cita ASC, c.hora_inicio ASC LIMIT 100"
        
        results = db.execute(query, params).fetchall()
        
        citas = []
        for r in results:
            citas.append({
                "id": r[0],
                "cliente_id": r[1],
                "barberia_id": r[2],
                "servicio_id": r[3],
                "fecha_cita": str(r[4]),
                "hora_inicio": str(r[5]),
                "hora_fin": str(r[6]),
                "estado": r[7],
                "notas_cliente": r[8],
                "notas_barbero": r[9],
                "precio_total": float(r[10]),
                "fecha_creacion": str(r[11]),
                "cliente_nombre": r[12],
                "cliente_email": r[13],
                "barberia_nombre": r[14],
                "servicio_nombre": r[15],
                "duracion_minutos": r[16]
            })
        
        return {
            "success": True,
            "data": citas,
            "total": len(citas)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error al obtener citas: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al obtener las citas"
        )

@router.get("/horarios-disponibles/{barberia_id}")
async def obtener_horarios_disponibles(
    barberia_id: int,
    fecha: str,
    duracion_minutos: int,
    db: Session = Depends(get_db)
):
    """Obtiene los horarios disponibles para una fecha"""
    try:
        fecha_obj = datetime.strptime(fecha, "%Y-%m-%d").date()
        
        # Obtener horario de la barbería
        barberia = db.execute(
            """
            SELECT horario_apertura, horario_cierre 
            FROM barberias 
            WHERE id = :barberia_id AND estado = 'ACTIVA'
            """,
            {"barberia_id": barberia_id}
        ).fetchone()
        
        if not barberia:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Barbería no encontrada"
            )
        
        hora_apertura = barberia[0]
        hora_cierre = barberia[1]
        
        # Obtener citas existentes
        citas_existentes = db.execute(
            """
            SELECT hora_inicio, hora_fin
            FROM citas
            WHERE barberia_id = :barberia_id
            AND fecha_cita = :fecha
            AND estado NOT IN ('CANCELADA', 'NO_ASISTIO')
            ORDER BY hora_inicio
            """,
            {"barberia_id": barberia_id, "fecha": fecha_obj}
        ).fetchall()
        
        # Generar horarios disponibles (cada 30 minutos)
        horarios_disponibles = []
        hora_actual = datetime.combine(date.today(), hora_apertura)
        hora_fin_dia = datetime.combine(date.today(), hora_cierre)
        
        while hora_actual < hora_fin_dia:
            hora_fin_turno = hora_actual + timedelta(minutes=duracion_minutos)
            
            if hora_fin_turno.time() <= hora_cierre:
                # Verificar si está disponible
                disponible = True
                for cita in citas_existentes:
                    cita_inicio = datetime.combine(date.today(), cita[0])
                    cita_fin = datetime.combine(date.today(), cita[1])
                    
                    if (hora_actual < cita_fin and hora_fin_turno > cita_inicio):
                        disponible = False
                        break
                
                if disponible:
                    horarios_disponibles.append(hora_actual.strftime("%H:%M"))
            
            hora_actual += timedelta(minutes=30)
        
        return {
            "success": True,
            "data": horarios_disponibles,
            "fecha": fecha
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error al obtener horarios: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al obtener horarios disponibles"
        )

@router.patch("/{cita_id}/estado")
async def actualizar_estado_cita(
    cita_id: int,
    cita_update: CitaUpdate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Actualiza el estado de una cita"""
    try:
        # Solo barberos y admin
        if current_user["rol"] not in ["ADMIN", "BARBERO"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No tienes permisos para actualizar esta cita"
            )
        
        query = """
        UPDATE citas 
        SET estado = :estado,
            notas_barbero = :notas_barbero,
            fecha_actualizacion = CURRENT_TIMESTAMP
        WHERE id = :cita_id
        """
        
        db.execute(query, {
            "cita_id": cita_id,
            "estado": cita_update.estado.value,
            "notas_barbero": cita_update.notas_barbero
        })
        
        db.commit()
        
        cita_actualizada = obtener_cita_completa(db, cita_id)
        
        return {
            "success": True,
            "message": "Estado actualizado exitosamente",
            "data": cita_actualizada
        }
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Error al actualizar estado: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al actualizar el estado"
        )

@router.delete("/{cita_id}")
async def cancelar_cita(
    cita_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Cancela una cita"""
    try:
        # Verificar que la cita pertenece al usuario
        cita = db.execute(
            "SELECT cliente_id, estado FROM citas WHERE id = :cita_id",
            {"cita_id": cita_id}
        ).fetchone()
        
        if not cita:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Cita no encontrada"
            )
        
        if cita[0] != current_user["id"] and current_user["rol"] != "ADMIN":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No tienes permisos para cancelar esta cita"
            )
        
        if cita[1] in ['COMPLETADA', 'CANCELADA']:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No se puede cancelar una cita completada o ya cancelada"
            )
        
        db.execute(
            "UPDATE citas SET estado = 'CANCELADA' WHERE id = :cita_id",
            {"cita_id": cita_id}
        )
        db.commit()
        
        return {
            "success": True,
            "message": "Cita cancelada exitosamente"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Error al cancelar cita: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al cancelar la cita"
        )