# app/routers/dashboard.py
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import date, datetime
from ..database import get_db
from ..models import User, Barberia
from ..models import RolEnum  # Enum de roles
from ..models import Cita  # Asegúrate de importar tu modelo de citas real

router = APIRouter(
    prefix="/dashboard",
    tags=["Dashboard"]
)


@router.get("/")
def obtener_estadisticas(db: Session = Depends(get_db)):
    """ Devuelve las estadísticas generales del sistema para el panel admin """
    try:
        # === FECHAS BASE ===
        hoy = date.today()
        primer_dia_mes = hoy.replace(day=1)

        # === USUARIOS ===
        total_usuarios = db.query(User).count()
        total_barberos = db.query(User).filter(User.rol == RolEnum.BARBERO).count()
        total_clientes = db.query(User).filter(User.rol == RolEnum.CLIENTE).count()
        total_admins = db.query(User).filter(User.rol == RolEnum.ADMIN).count()

        # === BARBERÍAS ===
        total_barberias = db.query(Barberia).count()

        # === CITAS ===
        total_citas = db.query(Cita).count()
        citas_hoy = db.query(Cita).filter(Cita.fecha_cita == hoy).count()
        citas_mes = db.query(Cita).filter(Cita.fecha_cita >= primer_dia_mes).count()

        completadas = db.query(Cita).filter(Cita.estado == "COMPLETADA").count()
        pendientes = db.query(Cita).filter(Cita.estado == "PENDIENTE").count()
        confirmadas = db.query(Cita).filter(Cita.estado == "CONFIRMADA").count()
        canceladas = db.query(Cita).filter(Cita.estado == "CANCELADA").count()

        # === INGRESOS ===
        from sqlalchemy import func
        ingresos_mes = (
            db.query(Cita)
            .filter(Cita.fecha_cita >= primer_dia_mes)
            .filter(Cita.estado == "COMPLETADA")
            .with_entities(func.sum(Cita.precio_total))
            .scalar()
        ) or 0.0

        # === USUARIOS RECIENTES ===
        recientes = (
            db.query(User)
            .order_by(User.id.desc())
            .limit(5)
            .all()
        )
        usuarios_recientes = [
            {"nombres": u.nombres, "apellidos": u.apellidos, "rol": u.rol}
            for u in recientes
        ]

        # === FORMATO JSON FINAL ===
        return {
            "totalUsuarios": total_usuarios,
            "totalBarberias": total_barberias,
            "totalCitas": total_citas,
            "citasHoy": citas_hoy,
            "ingresosMes": float(ingresos_mes),
            "nuevosUsuariosHoy": 0,  # opcional
            "usuariosPorRol": [
                {"name": "ADMIN", "value": total_admins, "color": "#2196F3"},
                {"name": "BARBERO", "value": total_barberos, "color": "#9C27B0"},
                {"name": "CLIENTE", "value": total_clientes, "color": "#4CAF50"},
            ],
            "citasPorEstado": [
                {"name": "PENDIENTE", "value": pendientes, "color": "#FF9800"},
                {"name": "CONFIRMADA", "value": confirmadas, "color": "#2196F3"},
                {"name": "COMPLETADA", "value": completadas, "color": "#4CAF50"},
                {"name": "CANCELADA", "value": canceladas, "color": "#F44336"},
            ],
            "usuariosRecientes": usuarios_recientes,
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error al generar estadísticas: {str(e)}")
