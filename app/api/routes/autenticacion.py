from fastapi import APIRouter, Depends

from Sistema_Tensado.app.api.deps import usuario_actual
from Sistema_Tensado.app.models.usuario_central import UsuarioCentral
from Sistema_Tensado.app.schemas.autenticacion import PerfilUsuarioRespuesta


router = APIRouter(prefix="/api/autenticacion", tags=["Autenticación"])


@router.get("/yo", response_model=PerfilUsuarioRespuesta)
def yo(usuario: UsuarioCentral = Depends(usuario_actual)):
    """Devuelve la identidad validada por Gestión de Usuarios."""
    return usuario
