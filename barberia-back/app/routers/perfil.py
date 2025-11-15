from fastapi import APIRouter, UploadFile, File, HTTPException, Depends
from sqlalchemy.orm import Session
from .. import models, schemas, database, auth
import os
from datetime import datetime

router = APIRouter(
    prefix="/api/perfil",
    tags=["Perfil de Usuario"]
)

# Carpeta donde se guardarán las fotos de perfil
PERFIL_DIR = os.path.join(os.path.dirname(__file__), "..", "assets", "perfiles")
os.makedirs(PERFIL_DIR, exist_ok=True)

SERVER_URL = "http://192.168.1.8:8082"  # 🔥 URL DEL BACKEND


def get_db():
    db = database.SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ======================
# SUBIR FOTO DE PERFIL
# ======================
@router.post("/foto", response_model=schemas.UserOut)
async def subir_foto_perfil(
    file: UploadFile = File(...),
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db)
):
    """
    Sube una foto de perfil para el usuario autenticado
    """
    # Validar tipo de archivo
    allowed_types = ["image/jpeg", "image/jpg", "image/png", "image/webp"]
    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail="Tipo de archivo no permitido. Solo se permiten imágenes JPG, PNG o WEBP"
        )

    # Validar tamaño (máximo 5MB)
    file.file.seek(0, 2)
    file_size = file.file.tell()
    file.file.seek(0)

    if file_size > 5 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="El archivo es muy grande. Máximo 5MB")

    # Generar nombre único
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    extension = file.filename.split(".")[-1]
    filename = f"user_{current_user.id}_{timestamp}.{extension}"
    file_path = os.path.join(PERFIL_DIR, filename)

    # Guardar archivo
    try:
        with open(file_path, "wb") as f:
            content = await file.read()
            f.write(content)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error al guardar el archivo: {str(e)}")

    # URL COMPLETA DEL SERVIDOR 🔥 (esto es lo que Expo necesita)
    foto_url = f"{SERVER_URL}/assets/perfiles/{filename}"

    # Guardar en BD
    current_user.foto_perfil = foto_url
    db.commit()
    db.refresh(current_user)

    return current_user


# ======================
# OBTENER FOTO DE PERFIL
# ======================
@router.get("/foto/{user_id}")
def obtener_foto_perfil(user_id: int, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")

    if not user.foto_perfil:
        return {"foto_url": f"{SERVER_URL}/assets/logo.jpg"}

    return {"foto_url": user.foto_perfil}


# ======================
# ELIMINAR FOTO DE PERFIL
# ======================
@router.delete("/foto")
def eliminar_foto_perfil(
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db)
):
    if not current_user.foto_perfil:
        raise HTTPException(status_code=404, detail="No tienes foto de perfil")

    try:
        file_path = os.path.join(
            os.path.dirname(__file__), "..",
            current_user.foto_perfil.replace(SERVER_URL + "/", "")
        )
        if os.path.exists(file_path):
            os.remove(file_path)
    except Exception as e:
        print(f"Error al eliminar archivo: {e}")

    current_user.foto_perfil = None
    db.commit()

    return {"message": "Foto de perfil eliminada exitosamente"}
