from pydantic import BaseModel, Field, EmailStr
from typing import Optional, List
from datetime import date, time, datetime
from enum import Enum
from decimal import Decimal


# ===========================
# ENUMS
# ===========================
class RolEnum(str, Enum):
    ADMIN = "ADMIN"
    BARBERO = "BARBERO"
    CLIENTE = "CLIENTE"


class EstadoCita(str, Enum):
    PENDIENTE = "PENDIENTE"
    CONFIRMADA = "CONFIRMADA"
    COMPLETADA = "COMPLETADA"
    CANCELADA = "CANCELADA"
    NO_ASISTIO = "NO_ASISTIO"


class EstadoBarberia(str, Enum):
    ACTIVA = "ACTIVA"
    INACTIVA = "INACTIVA"
    PENDIENTE = "PENDIENTE"


class EstadoServicio(str, Enum):
    ACTIVO = "ACTIVO"
    INACTIVO = "INACTIVO"


# ===========================
# SCHEMAS DE USUARIO
# ===========================
class UserBase(BaseModel):
    identificacion: str
    nombres: str
    apellidos: str
    fecha_nacimiento: date
    municipio: str
    rol: Optional[RolEnum] = RolEnum.CLIENTE
    email: EmailStr
    foto_perfil: Optional[str] = None


class UserCreate(UserBase):
    contrasena: str = Field(..., min_length=6)


class UserUpdate(BaseModel):
    nombres: Optional[str] = None
    apellidos: Optional[str] = None
    fecha_nacimiento: Optional[date] = None
    municipio: Optional[str] = None
    rol: Optional[RolEnum] = None
foto_perfil: Optional[str] = None

class UserOut(BaseModel):
    id: int
    identificacion: str
    nombres: str
    apellidos: str
    fecha_nacimiento: date
    municipio: str
    rol: RolEnum
    email: EmailStr
    foto_perfil: Optional[str] = None

    class Config:
        orm_mode = True


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class TokenData(BaseModel):
    identificacion: Optional[str] = None


# ===========================
# SCHEMAS DE SERVICIO
# ===========================
class ServicioBase(BaseModel):
    nombre: str
    descripcion: Optional[str] = None
    precio: Decimal
    duracion_minutos: int
    foto: Optional[str] = None


class ServicioCreate(ServicioBase):
    barberia_id: int


class ServicioUpdate(BaseModel):
    nombre: Optional[str] = None
    descripcion: Optional[str] = None
    precio: Optional[Decimal] = None
    duracion_minutos: Optional[int] = None
    foto: Optional[str] = None
    estado: Optional[EstadoServicio] = None


class ServicioOut(ServicioBase):
    id: int
    barberia_id: int
    estado: EstadoServicio
    fecha_creacion: datetime

    class Config:
        orm_mode = True


# ===========================
# SCHEMAS DE BARBERÍA
# ===========================
class BarberiaBase(BaseModel):
    nombre_comercial: str
    descripcion: Optional[str] = None
    telefono: Optional[str] = None
    direccion: Optional[str] = None
    latitud: Optional[Decimal] = None
    longitud: Optional[Decimal] = None
    horario_apertura: Optional[time] = None
    horario_cierre: Optional[time] = None
    dias_laborales: Optional[List[str]] = None


class BarberiaCreate(BarberiaBase):
    barbero_id: int


class BarberiaUpdate(BaseModel):
    nombre_comercial: Optional[str] = None
    descripcion: Optional[str] = None
    telefono: Optional[str] = None
    direccion: Optional[str] = None
    horario_apertura: Optional[time] = None
    horario_cierre: Optional[time] = None
    dias_laborales: Optional[List[str]] = None
    estado: Optional[EstadoBarberia] = None


class BarberiaOut(BarberiaBase):
    id: int
    barbero_id: int
    estado: EstadoBarberia
    calificacion_promedio: Decimal
    total_resenas: int
    fecha_registro: datetime
    
    # Datos adicionales
    barbero_nombres: Optional[str] = None
    barbero_apellidos: Optional[str] = None
    total_servicios: Optional[int] = 0
    servicios: Optional[List[ServicioOut]] = []

    class Config:
        orm_mode = True


# ===========================
# SCHEMAS DE CITAS
# ===========================
class CitaBase(BaseModel):
    cliente_id: int
    barberia_id: int
    servicio_id: int
    fecha_cita: date
    hora_inicio: str  # Formato "HH:MM"
    notas_cliente: Optional[str] = None


class CitaCreate(CitaBase):
    pass


class CitaUpdate(BaseModel):
    estado: Optional[EstadoCita] = None
    notas_barbero: Optional[str] = None


class CitaOut(BaseModel):
    id: int
    cliente_id: int
    barberia_id: int
    servicio_id: int
    fecha_cita: date
    hora_inicio: str
    hora_fin: Optional[str]
    estado: EstadoCita
    notas_cliente: Optional[str]
    notas_barbero: Optional[str]
    precio_total: Decimal
    fecha_creacion: datetime
    
    # Datos relacionados
    cliente_nombre: Optional[str] = None
    barberia_nombre: Optional[str] = None
    servicio_nombre: Optional[str] = None
    duracion_minutos: Optional[int] = None
    
    class Config:
        orm_mode = True


# ===========================
# SCHEMAS DE GALERÍA
# ===========================
class TipoGaleria(str, Enum):
    TRABAJO = "TRABAJO"
    INSTALACIONES = "INSTALACIONES"
    EQUIPO = "EQUIPO"
    OTRO = "OTRO"


class GaleriaBase(BaseModel):
    barberia_id: int
    descripcion: Optional[str] = None
    tipo: Optional[TipoGaleria] = TipoGaleria.TRABAJO
    orden: Optional[int] = 0


class GaleriaCreate(GaleriaBase):
    pass


class GaleriaOut(GaleriaBase):
    id: int
    foto_url: str
    fecha_subida: datetime

    class Config:
        orm_mode = True
