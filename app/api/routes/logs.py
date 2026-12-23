from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from Sistema_Tensado.app.api.deps import get_db, usuario_actual
from Sistema_Tensado.app.models.tensado import LogTensado
from Sistema_Tensado.app.models.usuario_central import UsuarioCentral
from Sistema_Tensado.app.schemas.tensado import LogRespuesta
from Sistema_Tensado.app.services.tensado_service import TensadoService


router = APIRouter(prefix="/api/obras/{obra_id}/logs", tags=["Auditoría"], dependencies=[Depends(usuario_actual)])


@router.get("", response_model=list[LogRespuesta])
def listar(obra_id: int, limit: int = Query(100, ge=1, le=500), db: Session = Depends(get_db), usuario: UsuarioCentral = Depends(usuario_actual)):
    TensadoService.obtener_obra_accesible(db, obra_id, usuario.usuario_id)
    return db.query(LogTensado).filter_by(obra_id=obra_id).order_by(LogTensado.created_at.desc(), LogTensado.log_id.desc()).limit(limit).all()
