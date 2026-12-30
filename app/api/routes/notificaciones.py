from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from Sistema_Tensado.app.api.deps import get_db, usuario_actual
from Sistema_Tensado.app.models.usuario_central import UsuarioCentral
from Sistema_Tensado.app.schemas.tensado import NotificacionesLeidasCrear, NotificacionesLeidasRespuesta
from Sistema_Tensado.app.services.tensado_service import TensadoService


router = APIRouter(prefix="/api/notificaciones", tags=["Notificaciones"], dependencies=[Depends(usuario_actual)])


@router.get("/leidas", response_model=NotificacionesLeidasRespuesta)
def listar_leidas(db: Session = Depends(get_db), usuario: UsuarioCentral = Depends(usuario_actual)):
    return NotificacionesLeidasRespuesta(
        claves=TensadoService.listar_notificaciones_leidas(db, usuario.usuario_id)
    )


@router.post("/leidas", response_model=NotificacionesLeidasRespuesta)
def marcar_leidas(
    datos: NotificacionesLeidasCrear,
    db: Session = Depends(get_db),
    usuario: UsuarioCentral = Depends(usuario_actual),
):
    return NotificacionesLeidasRespuesta(
        claves=TensadoService.marcar_notificaciones_leidas(db, usuario.usuario_id, datos.obtener_claves())
    )
