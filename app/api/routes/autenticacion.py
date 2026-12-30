from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from Sistema_Tensado.app.api.deps import get_db, usuario_actual
from Sistema_Tensado.app.models.usuario_central import UsuarioCentral
from Sistema_Tensado.app.schemas.autenticacion import PerfilUsuarioRespuesta
from Sistema_Tensado.app.services.tensado_service import TensadoService


router = APIRouter(prefix="/api/autenticacion", tags=["Autenticación"])


@router.get("/yo", response_model=PerfilUsuarioRespuesta)
def yo(db: Session = Depends(get_db), usuario: UsuarioCentral = Depends(usuario_actual)):
    """Devuelve la identidad validada por Gestión de Usuarios y su empresa si existe."""
    perfil = TensadoService.obtener_empresa_usuario(db, usuario.usuario_id)
    return PerfilUsuarioRespuesta(
        usuario_id=usuario.usuario_id,
        username=usuario.username,
        nombre=usuario.nombre,
        email=usuario.email,
        activo=usuario.activo,
        empresa=perfil.empresa if perfil else None,
    )
