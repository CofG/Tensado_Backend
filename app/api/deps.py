from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from Sistema_Tensado.app.core.database import get_db
from Sistema_Tensado.app.models.usuario_central import UsuarioCentral
from Sistema_Tensado.app.repositories.gestion_usuarios_repository import (
    CredencialesCentralesInvalidasError,
    GestionUsuariosNoDisponibleError,
    GestionUsuariosRepository,
)


esquema_bearer = HTTPBearer(auto_error=False)


def usuario_actual(credenciales: HTTPAuthorizationCredentials = Depends(esquema_bearer)) -> UsuarioCentral:
    if not credenciales:
        raise HTTPException(401, "No autenticado", {"WWW-Authenticate": "Bearer"})
    try:
        perfil = GestionUsuariosRepository.obtener_perfil(credenciales.credentials)
        permisos = GestionUsuariosRepository.obtener_mis_permisos(credenciales.credentials)
        tiene_tensado = any(
            str(sistema.get("codigo", "")).upper() == "TENSADO"
            for sistema in permisos.get("sistemas", [])
        )
        if not tiene_tensado:
            raise HTTPException(403, "No tiene acceso al sistema TENSADO")
        return UsuarioCentral(
            usuario_id=int(perfil["usuario_id"]),
            username=str(perfil["username"]),
            nombre=str(perfil.get("nombre") or perfil["username"]),
            email=str(perfil["email"]),
            activo=bool(perfil["activo"]),
            token=credenciales.credentials,
        )
    except HTTPException:
        raise
    except (KeyError, TypeError, ValueError) as exc:
        raise HTTPException(401, "Token inválido", {"WWW-Authenticate": "Bearer"}) from exc
    except CredencialesCentralesInvalidasError as exc:
        raise HTTPException(401, "Sesión inválida o usuario inactivo") from exc
    except GestionUsuariosNoDisponibleError as exc:
        raise HTTPException(503, "Gestión de Usuarios no está disponible") from exc


__all__ = ["get_db", "usuario_actual"]
