import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from Sistema_Tensado.app.core.config import CRM_URL


class OportunidadNoEncontradaError(Exception):
    pass


class CrmNoDisponibleError(Exception):
    pass


class CrmRepository:
    @staticmethod
    def obtener_oportunidad(oportunidad_id: int, token: str) -> dict:
        request = Request(
            f"{CRM_URL}/api/oportunidades/{oportunidad_id}",
            headers={"Authorization": f"Bearer {token}"},
        )
        try:
            with urlopen(request, timeout=8) as response:
                return json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            if exc.code == 404:
                raise OportunidadNoEncontradaError from exc
            raise CrmNoDisponibleError from exc
        except (URLError, TimeoutError) as exc:
            raise CrmNoDisponibleError from exc
