from fastapi import FastAPI

from app.routers import perfil
from .database import engine, Base
from .routers import users, auth_router, citas, estadisticas, barberias, galeria  # ✅ Se agregó galeria
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles


# Crear tablas si no existen
Base.metadata.create_all(bind=engine)

# Inicialización de la app
app = FastAPI(
    title="Barbería JCR - API Completa",
    description="Sistema completo de gestión de barberías con usuarios, citas, servicios y estadísticas",
    version="2.0.0"
)

# Configuración CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # En producción especificar dominios
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ==========================
# 📁 Archivos estáticos
# ==========================
app.mount("/assets", StaticFiles(directory="app/assets"), name="assets")

# ==========================
# 🚀 Routers
# ==========================
app.include_router(auth_router.router)
app.include_router(users.router)
app.include_router(barberias.router)
app.include_router(citas.router)
app.include_router(estadisticas.router)
app.include_router(galeria.router)  # ✅ Nuevo router
app.include_router(perfil.router)  # ✅ Nuevo router de perfil


# ==========================
# 🌐 Endpoints base
# ==========================
@app.get("/")
def root():
    return {
        "msg": "🎉 API Barbería JCR funcionando correctamente",
        "version": "2.0.0",
        "endpoints": {
            "auth": "/auth",
            "users": "/users",
            "barberias": "/api/barberias",
            "citas": "/api/citas",
            "estadisticas": "/api/estadisticas",
            "galeria": "/api/galeria"  # ✅ Nuevo endpoint agregado
        }
    }


@app.get("/health")
def health_check():
    return {"status": "OK", "message": "Sistema operativo"}
