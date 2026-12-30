from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from Sistema_Tensado.app.api.deps import get_db, usuario_actual
from Sistema_Tensado.app.models.tensado import Solicitud
from Sistema_Tensado.app.models.usuario_central import UsuarioCentral
from Sistema_Tensado.app.schemas.tensado import SolicitudActualizar, SolicitudCrear, SolicitudEstadoActualizar, SolicitudRespuesta
from Sistema_Tensado.app.services.tensado_service import TensadoService


router = APIRouter(prefix="/api/obras/{obra_id}/solicitudes", tags=["Solicitudes"], dependencies=[Depends(usuario_actual)])


def _serializar_solicitud(db: Session, solicitud: Solicitud) -> SolicitudRespuesta:
    perfil = TensadoService.obtener_empresa_usuario(db, solicitud.solicitado_por_usuario_id)
    return SolicitudRespuesta.model_validate(solicitud).model_copy(
        update={"empresa": perfil.empresa if perfil else None}
    )


@router.get("", response_model=list[SolicitudRespuesta])
def listar(obra_id: int, estado: str | None = None, skip: int = Query(0, ge=0), limit: int = Query(100, ge=1, le=500), db: Session = Depends(get_db), usuario: UsuarioCentral = Depends(usuario_actual)):
    TensadoService.obtener_obra_accesible(db, obra_id, usuario.usuario_id)
    consulta = db.query(Solicitud.solicitud_id.label("solicitud_id"), func.row_number().over(order_by=(Solicitud.created_at.desc(), Solicitud.solicitud_id.desc())).label("fila")).filter_by(obra_id=obra_id)
    if estado:
        consulta = consulta.filter(Solicitud.estado == estado.upper())
    filas = consulta.subquery()
    solicitudes = (
        db.query(Solicitud)
        .join(filas, filas.c.solicitud_id == Solicitud.solicitud_id)
        .filter(filas.c.fila > skip, filas.c.fila <= skip + limit)
        .order_by(filas.c.fila)
        .all()
    )
    empresas = TensadoService.mapear_empresas_por_usuario(db, {s.solicitado_por_usuario_id for s in solicitudes})
    return [
        SolicitudRespuesta.model_validate(s).model_copy(
            update={"empresa": empresas.get(s.solicitado_por_usuario_id)}
        )
        for s in solicitudes
    ]


@router.post("", response_model=SolicitudRespuesta, status_code=status.HTTP_201_CREATED)
def crear(obra_id: int, datos: SolicitudCrear, db: Session = Depends(get_db), usuario: UsuarioCentral = Depends(usuario_actual)):
    TensadoService.obtener_obra_accesible(db, obra_id, usuario.usuario_id)
    return _serializar_solicitud(db, TensadoService.crear_solicitud(db, obra_id, datos, usuario.usuario_id))


@router.get("/{solicitud_id}", response_model=SolicitudRespuesta)
def obtener(obra_id: int, solicitud_id: int, db: Session = Depends(get_db), usuario: UsuarioCentral = Depends(usuario_actual)):
    TensadoService.obtener_obra_accesible(db, obra_id, usuario.usuario_id)
    solicitud = db.query(Solicitud).filter_by(solicitud_id=solicitud_id, obra_id=obra_id).first()
    if solicitud is None:
        raise HTTPException(404, "Solicitud no encontrada")
    return _serializar_solicitud(db, solicitud)


@router.patch("/{solicitud_id}", response_model=SolicitudRespuesta)
def actualizar(obra_id: int, solicitud_id: int, datos: SolicitudActualizar, db: Session = Depends(get_db), usuario: UsuarioCentral = Depends(usuario_actual)):
    TensadoService.obtener_obra_accesible(db, obra_id, usuario.usuario_id)
    solicitud = db.query(Solicitud).filter_by(solicitud_id=solicitud_id, obra_id=obra_id).first()
    if solicitud is None:
        raise HTTPException(404, "Solicitud no encontrada")
    return _serializar_solicitud(db, TensadoService.actualizar_solicitud(db, solicitud, datos, usuario.usuario_id))


@router.patch("/{solicitud_id}/estado", response_model=SolicitudRespuesta)
def cambiar_estado(obra_id: int, solicitud_id: int, datos: SolicitudEstadoActualizar, db: Session = Depends(get_db), usuario: UsuarioCentral = Depends(usuario_actual)):
    TensadoService.obtener_obra_accesible(db, obra_id, usuario.usuario_id)
    solicitud = db.query(Solicitud).filter_by(solicitud_id=solicitud_id, obra_id=obra_id).first()
    if solicitud is None:
        raise HTTPException(404, "Solicitud no encontrada")
    return _serializar_solicitud(db, TensadoService.cambiar_estado_solicitud(db, solicitud, datos, usuario.usuario_id))
