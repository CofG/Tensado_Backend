import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from Sistema_Tensado.app.core.config import GESTION_USUARIOS_URL


class CredencialesCentralesInvalidasError(Exception):
    pass


class GestionUsuariosNoDisponibleError(Exception):
    pass


class GestionUsuariosRepository:
    @staticmethod
    def _consultar(path: str, token: str) -> dict:
        request = Request(f"{GESTION_USUARIOS_URL}{path}", headers={"Authorization": f"Bearer {token}"})
        try:
            with urlopen(request, timeout=5) as response:
                return json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            if exc.code in (401, 403):
                raise CredencialesCentralesInvalidasError from exc
            raise GestionUsuariosNoDisponibleError from exc
        except (URLError, TimeoutError) as exc:
            raise GestionUsuariosNoDisponibleError from exc

    @classmethod
    def obtener_perfil(cls, token: str) -> dict:
        return cls._consultar("/api/autenticacion/yo", token)

    @classmethod
    def obtener_mis_permisos(cls, token: str) -> dict:
        return cls._consultar("/api/autenticacion/mis-permisos", token)

    @classmethod
    def usuario_tiene_acceso_tensado(cls, token: str, usuario_id: int) -> bool:
        datos = cls._consultar("/api/usuarios/por-sistema/TENSADO", token)
        return any(int(usuario["usuario_id"]) == usuario_id for usuario in datos.get("usuarios", []))
