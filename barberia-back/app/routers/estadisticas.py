from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func, and_, or_
from datetime import date, datetime, timedelta
from ..database import get_db
from ..models import User, Cita, Barberia, RolEnum, EstadoCitaEnum

router = APIRouter(
    prefix="/api/estadisticas",
    tags=["Estadísticas"]
)


@router.get("/dashboard")
def obtener_estadisticas_completas(db: Session = Depends(get_db)):
    """
    Devuelve estadísticas completas del dashboard administrativo
    """
    try:
        # === FECHAS ===
        hoy = date.today()
        primer_dia_mes = hoy.replace(day=1)
        hace_7_dias = hoy - timedelta(days=7)

        # === USUARIOS ===
        total_usuarios = db.query(User).count()
        total_clientes = db.query(User).filter(User.rol == RolEnum.CLIENTE).count()
        total_barberos = db.query(User).filter(User.rol == RolEnum.BARBERO).count()
        total_admins = db.query(User).filter(User.rol == RolEnum.ADMIN).count()
        
        # Nuevos usuarios hoy
        nuevos_usuarios_hoy = db.query(User).filter(
            func.date(User.id) == hoy  # Aproximación
        ).count()

        # === BARBERÍAS ===
        total_barberias = db.query(Barberia).count()
        barberias_activas = db.query(Barberia).filter(Barberia.estado == "ACTIVA").count()
        barberias_pendientes = db.query(Barberia).filter(Barberia.estado == "PENDIENTE").count()
        barberias_inactivas = db.query(Barberia).filter(Barberia.estado == "INACTIVA").count()

        # === CITAS ===
        total_citas = db.query(Cita).count()
        citas_completadas = db.query(Cita).filter(Cita.estado == EstadoCitaEnum.COMPLETADA).count()
        citas_canceladas = db.query(Cita).filter(Cita.estado == EstadoCitaEnum.CANCELADA).count()
        citas_pendientes = db.query(Cita).filter(Cita.estado == EstadoCitaEnum.PENDIENTE).count()
        citas_confirmadas = db.query(Cita).filter(Cita.estado == EstadoCitaEnum.CONFIRMADA).count()
        
        # Citas de hoy
        citas_hoy = db.query(Cita).filter(Cita.fecha_cita == hoy).count()

        # === INGRESOS ===
        ingresos_mes = db.query(func.sum(Cita.precio_total)).filter(
            Cita.fecha_cita >= primer_dia_mes,
            Cita.estado == EstadoCitaEnum.COMPLETADA
        ).scalar() or 0.0

        # === USUARIOS POR ROL (para gráfica de pastel) ===
        usuarios_por_rol = [
            {"name": "Clientes", "value": total_clientes, "color": "#4CAF50"},
            {"name": "Barberos", "value": total_barberos, "color": "#2196F3"},
            {"name": "Admins", "value": total_admins, "color": "#FF9800"}
        ]

        # === CITAS POR ESTADO (para gráfica de barras) ===
        citas_por_estado = [
            {"name": "Completadas", "value": citas_completadas, "color": "#4CAF50"},
            {"name": "Pendientes", "value": citas_pendientes, "color": "#FFC107"},
            {"name": "Confirmadas", "value": citas_confirmadas, "color": "#2196F3"},
            {"name": "Canceladas", "value": citas_canceladas, "color": "#F44336"}
        ]

        # === CITAS ÚLTIMOS 7 DÍAS (para gráfica de línea) ===
        citas_ultimos_7_dias = []
        for i in range(7):
            dia = hoy - timedelta(days=6-i)
            total_dia = db.query(Cita).filter(Cita.fecha_cita == dia).count()
            citas_ultimos_7_dias.append({
                "dia": dia.strftime("%d/%m"),
                "total": total_dia
            })

        # === USUARIOS RECIENTES ===
        usuarios_recientes = db.query(User).order_by(User.id.desc()).limit(5).all()

        # === RESPUESTA FINAL ===
        return {
            "totalUsuarios": total_usuarios,
            "totalBarberias": total_barberias,
            "totalCitas": total_citas,
            "citasHoy": citas_hoy,
            "ingresosMes": float(ingresos_mes),
            "nuevosUsuariosHoy": nuevos_usuarios_hoy,
            
            # Datos para gráficas
            "usuariosPorRol": usuarios_por_rol,
            "citasPorEstado": citas_por_estado,
            "citasUltimos7Dias": citas_ultimos_7_dias,
            
            # Actividad reciente
            "usuariosRecientes": [
                {
                    "id": u.id,
                    "nombres": u.nombres,
                    "apellidos": u.apellidos,
                    "email": u.email,
                    "rol": u.rol.value
                } for u in usuarios_recientes
            ]
        }

    except Exception as e:
        print(f"Error en estadísticas: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error al obtener estadísticas: {str(e)}")
