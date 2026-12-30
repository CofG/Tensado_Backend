from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from Sistema_Tensado.app.api.deps import get_db, usuario_actual
from Sistema_Tensado.app.models.tensado import ClientePerfil
from Sistema_Tensado.app.schemas.tensado import ClienteEmpresaActualizar, ClienteEmpresaRespuesta
from Sistema_Tensado.app.services.tensado_service import TensadoService


router = APIRouter(prefix="/api/clientes", tags=["Clientes"], dependencies=[Depends(usuario_actual)])


@router.get("/empresas", response_model=list[ClienteEmpresaRespuesta])
def listar_empresas(db: Session = Depends(get_db)):
    return db.query(ClientePerfil).order_by(ClientePerfil.usuario_id.asc()).all()


@router.get("/{usuario_id}/empresa", response_model=ClienteEmpresaRespuesta)
def obtener_empresa(usuario_id: int, db: Session = Depends(get_db)):
    perfil = TensadoService.obtener_empresa_usuario(db, usuario_id)
    if perfil is None:
        return ClienteEmpresaRespuesta(usuario_id=usuario_id, empresa=None)
    return perfil


@router.put("/{usuario_id}/empresa", response_model=ClienteEmpresaRespuesta)
def guardar_empresa(usuario_id: int, datos: ClienteEmpresaActualizar, db: Session = Depends(get_db)):
    return TensadoService.guardar_empresa_usuario(db, usuario_id, datos.empresa)
