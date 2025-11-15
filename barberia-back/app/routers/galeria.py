from fastapi import APIRouter, UploadFile, File, HTTPException, Depends
from sqlalchemy.orm import Session
from .. import models, schemas, database
import os
from datetime import datetime
from fastapi.responses import FileResponse

router = APIRouter(
    prefix="/api/galeria",
    tags=["Galería"]
)

# Carpeta donde se guardarán las imágenes
ASSETS_DIR = os.path.join(os.path.dirname(__file__), "..", "assets")
os.makedirs(ASSETS_DIR, exist_ok=True)


def get_db():
    db = database.SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ======================
# SUBIR IMAGEN
# ======================
@router.post("/upload", response_model=schemas.GaleriaOut)
def subir_imagen(
    barberia_id: int,
    tipo: schemas.TipoGaleria = schemas.TipoGaleria.TRABAJO,
    descripcion: str = "",
    orden: int = 0,
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    # Nombre único
    filename = f"{datetime.now().strftime('%Y%m%d%H%M%S')}_{file.filename}"
    file_path = os.path.join(ASSETS_DIR, filename)

    # Guardar archivo
    with open(file_path, "wb") as f:
        f.write(file.file.read())

    # Registrar en BD
    nuevo = models.Galeria(
        barberia_id=barberia_id,
        foto_url=f"/assets/{filename}",
        descripcion=descripcion,
        tipo=tipo,
        orden=orden
    )
    db.add(nuevo)
    db.commit()
    db.refresh(nuevo)
    return nuevo


# ======================
# LISTAR IMÁGENES
# ======================
@router.get("/", response_model=list[schemas.GaleriaOut])
def listar_galeria(db: Session = Depends(get_db)):
    return db.query(models.Galeria).all()


# ======================
# ELIMINAR IMAGEN
# ======================
@router.delete("/{galeria_id}")
def eliminar_imagen(galeria_id: int, db: Session = Depends(get_db)):
    galeria = db.query(models.Galeria).filter(models.Galeria.id == galeria_id).first()
    if not galeria:
        raise HTTPException(status_code=404, detail="Imagen no encontrada")

    # Eliminar archivo físico
    file_path = os.path.join(ASSETS_DIR, os.path.basename(galeria.foto_url))
    if os.path.exists(file_path):
        os.remove(file_path)

    db.delete(galeria)
    db.commit()
    return {"msg": "Imagen eliminada correctamente"}


# ======================
# SERVIR ARCHIVO
# ======================
@router.get("/file/{filename}")
def obtener_imagen(filename: str):
    file_path = os.path.join(ASSETS_DIR, filename)
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="Archivo no encontrado")
    return FileResponse(file_path)
