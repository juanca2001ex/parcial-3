from sqlalchemy import (
    Column, Integer, String, Date, Enum, ForeignKey,
    Text, Numeric, Time, DateTime, func, JSON
)
from sqlalchemy.orm import relationship
from .database import Base
import enum


# ===========================
# ENUMS
# ===========================
class RolEnum(str, enum.Enum):
    ADMIN = "ADMIN"
    BARBERO = "BARBERO"
    CLIENTE = "CLIENTE"


class EstadoCitaEnum(str, enum.Enum):
    PENDIENTE = "PENDIENTE"
    CONFIRMADA = "CONFIRMADA"
    COMPLETADA = "COMPLETADA"
    CANCELADA = "CANCELADA"
    NO_ASISTIO = "NO_ASISTIO"


class EstadoBarberiaEnum(str, enum.Enum):
    ACTIVA = "ACTIVA"
    INACTIVA = "INACTIVA"
    PENDIENTE = "PENDIENTE"


class EstadoServicioEnum(str, enum.Enum):
    ACTIVO = "ACTIVO"
    INACTIVO = "INACTIVO"


# ===========================
# MODELO DE USUARIO
# ===========================
class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    identificacion = Column(String(50), unique=True, index=True, nullable=False)
    nombres = Column(String(100), nullable=False)
    apellidos = Column(String(100), nullable=False)
    fecha_nacimiento = Column(Date, nullable=False)
    municipio = Column(String(100), nullable=False)
    contrasena = Column(String(255), nullable=False)
    rol = Column(Enum(RolEnum), default=RolEnum.CLIENTE, nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    foto_perfil = Column(String(500), nullable=True)  # URL de la foto de perfil

    # Relaciones
    barberias = relationship("Barberia", back_populates="barbero", cascade="all, delete-orphan")
    citas_como_cliente = relationship("Cita", foreign_keys="[Cita.cliente_id]", back_populates="cliente")


# ===========================
# MODELO DE BARBERÍA
# ===========================
class Barberia(Base):
    __tablename__ = "barberias"
    
    id = Column(Integer, primary_key=True, index=True)
    barbero_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    nombre_comercial = Column(String(200), nullable=False)
    descripcion = Column(Text)
    telefono = Column(String(20))
    direccion = Column(String(300))
    latitud = Column(Numeric(10, 8))
    longitud = Column(Numeric(11, 8))
    horario_apertura = Column(Time)
    horario_cierre = Column(Time)
    dias_laborales = Column(JSON)
    foto_perfil = Column(String(500))
    foto_portada = Column(String(500))
    estado = Column(Enum(EstadoBarberiaEnum), default=EstadoBarberiaEnum.PENDIENTE, nullable=False)
    calificacion_promedio = Column(Numeric(2, 1), default=0.0)
    total_resenas = Column(Integer, default=0)
    fecha_registro = Column(DateTime, default=func.now())
    fecha_actualizacion = Column(DateTime, default=func.now(), onupdate=func.now())

    # Relaciones
    barbero = relationship("User", back_populates="barberias")
    servicios = relationship("Servicio", back_populates="barberia", cascade="all, delete-orphan")
    citas = relationship("Cita", back_populates="barberia")
    galeria = relationship("Galeria", back_populates="barberia", cascade="all, delete-orphan")  # ✅ nueva relación


# ===========================
# MODELO DE SERVICIO
# ===========================
class Servicio(Base):
    __tablename__ = "servicios"

    id = Column(Integer, primary_key=True, index=True)
    barberia_id = Column(Integer, ForeignKey("barberias.id"), nullable=False)
    nombre = Column(String(150), nullable=False)
    descripcion = Column(Text)
    precio = Column(Numeric(10, 2), nullable=False)
    duracion_minutos = Column(Integer, nullable=False)
    foto = Column(String(500))
    estado = Column(Enum(EstadoServicioEnum), default=EstadoServicioEnum.ACTIVO)
    fecha_creacion = Column(DateTime, default=func.now())

    # Relaciones
    barberia = relationship("Barberia", back_populates="servicios")


# ===========================
# MODELO DE CITAS
# ===========================
class Cita(Base):
    __tablename__ = "citas"

    id = Column(Integer, primary_key=True, index=True)
    cliente_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    barberia_id = Column(Integer, ForeignKey("barberias.id"), nullable=False)
    servicio_id = Column(Integer, ForeignKey("servicios.id"), nullable=False)
    fecha_cita = Column(Date, nullable=False)
    hora_inicio = Column(Time, nullable=False)
    hora_fin = Column(Time, nullable=True)
    estado = Column(Enum(EstadoCitaEnum), default=EstadoCitaEnum.PENDIENTE)
    notas_cliente = Column(Text, nullable=True)
    notas_barbero = Column(Text, nullable=True)
    precio_total = Column(Numeric(10, 2), default=0.00)
    fecha_creacion = Column(DateTime, default=func.now())
    fecha_actualizacion = Column(DateTime, default=func.now(), onupdate=func.now())

    # Relaciones
    cliente = relationship("User", foreign_keys=[cliente_id], back_populates="citas_como_cliente")
    barberia = relationship("Barberia", back_populates="citas")
    servicio = relationship("Servicio")


# ===========================
# MODELO DE GALERÍA
# ===========================
class TipoGaleriaEnum(str, enum.Enum):
    TRABAJO = "TRABAJO"
    INSTALACIONES = "INSTALACIONES"
    EQUIPO = "EQUIPO"
    OTRO = "OTRO"


class Galeria(Base):
    __tablename__ = "galeria"

    id = Column(Integer, primary_key=True, index=True)
    barberia_id = Column(Integer, ForeignKey("barberias.id"), nullable=False)
    foto_url = Column(String(500), nullable=False)
    descripcion = Column(Text, nullable=True)
    tipo = Column(Enum(TipoGaleriaEnum), default=TipoGaleriaEnum.TRABAJO)
    orden = Column(Integer, default=0)
    fecha_subida = Column(DateTime, default=func.now())

    # Relaciones
    barberia = relationship("Barberia", back_populates="galeria")
