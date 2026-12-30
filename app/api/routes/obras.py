from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from Sistema_Tensado.app.api.deps import get_db, usuario_actual
from Sistema_Tensado.app.models.tensado import ObraUsuario
from Sistema_Tensado.app.models.usuario_central import UsuarioCentral
from Sistema_Tensado.app.schemas.tensado import ObraActualizar, ObraCrear, ObraRespuesta, ObraUsuarioCrear, ObraUsuarioRespuesta
from Sistema_Tensado.app.services.tensado_service import TensadoService


router = APIRouter(prefix="/api/obras", tags=["Obras"], dependencies=[Depends(usuario_actual)])


@router.get("", response_model=list[ObraRespuesta])
def listar(skip: int = Query(0, ge=0), limit: int = Query(100, ge=1, le=500), db: Session = Depends(get_db), usuario: UsuarioCentral = Depends(usuario_actual)):
    return TensadoService.listar_obras(db, usuario.usuario_id, skip, limit)


@router.post("", response_model=ObraRespuesta, status_code=status.HTTP_201_CREATED)
def crear(datos: ObraCrear, db: Session = Depends(get_db), usuario: UsuarioCentral = Depends(usuario_actual)):
    return TensadoService.crear_obra(db, datos.oportunidad_id, usuario.usuario_id, usuario.token)


@router.get("/{obra_id}", response_model=ObraRespuesta)
def obtener(obra_id: int, db: Session = Depends(get_db), usuario: UsuarioCentral = Depends(usuario_actual)):
    return TensadoService.obtener_obra_accesible(db, obra_id, usuario.usuario_id)


@router.patch("/{obra_id}", response_model=ObraRespuesta)
def actualizar(obra_id: int, datos: ObraActualizar, db: Session = Depends(get_db), usuario: UsuarioCentral = Depends(usuario_actual)):
    obra = TensadoService.obtener_obra_accesible(db, obra_id, usuario.usuario_id)
    if datos.estado is None:
        raise HTTPException(422, "Debe indicar al menos un campo a actualizar")
    return TensadoService.actualizar_obra(db, obra, datos.estado, usuario.usuario_id)


@router.get("/{obra_id}/usuarios", response_model=list[ObraUsuarioRespuesta])
def listar_usuarios(obra_id: int, db: Session = Depends(get_db), usuario: UsuarioCentral = Depends(usuario_actual)):
    TensadoService.obtener_obra_accesible(db, obra_id, usuario.usuario_id)
    asignaciones = db.query(ObraUsuario).filter_by(obra_id=obra_id).order_by(ObraUsuario.usuario_id).all()
    empresas = TensadoService.mapear_empresas_por_usuario(db, {a.usuario_id for a in asignaciones})
    return [
        ObraUsuarioRespuesta.model_validate(a).model_copy(update={"empresa": empresas.get(a.usuario_id)})
        for a in asignaciones
    ]


@router.post("/{obra_id}/usuarios", response_model=ObraUsuarioRespuesta, status_code=status.HTTP_201_CREATED)
def asignar_usuario(obra_id: int, datos: ObraUsuarioCrear, db: Session = Depends(get_db), usuario: UsuarioCentral = Depends(usuario_actual)):
    TensadoService.obtener_obra_accesible(db, obra_id, usuario.usuario_id)
    asignacion = TensadoService.asignar_usuario(db, obra_id, datos.usuario_id, usuario.usuario_id, usuario.token)
    perfil = TensadoService.obtener_empresa_usuario(db, asignacion.usuario_id)
    return ObraUsuarioRespuesta.model_validate(asignacion).model_copy(
        update={"empresa": perfil.empresa if perfil else None}
    )


@router.delete("/{obra_id}/usuarios/{obra_usuario_id}", response_model=ObraUsuarioRespuesta)
def retirar_usuario(obra_id: int, obra_usuario_id: int, db: Session = Depends(get_db), usuario: UsuarioCentral = Depends(usuario_actual)):
    TensadoService.obtener_obra_accesible(db, obra_id, usuario.usuario_id)
    asignacion = db.query(ObraUsuario).filter_by(obra_id=obra_id, obra_usuario_id=obra_usuario_id).first()
    if asignacion is None:
        raise HTTPException(404, "Asignación no encontrada")
    asignacion = TensadoService.retirar_usuario(db, asignacion, usuario.usuario_id)
    perfil = TensadoService.obtener_empresa_usuario(db, asignacion.usuario_id)
    return ObraUsuarioRespuesta.model_validate(asignacion).model_copy(
        update={"empresa": perfil.empresa if perfil else None}
    )
