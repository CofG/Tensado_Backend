import os
from pathlib import Path

from dotenv import dotenv_values


ENV_PATH = Path(__file__).resolve().parents[2] / ".env"
ENV = {**dotenv_values(ENV_PATH), **os.environ}


def required_env(name: str) -> str:
    value = ENV.get(name)
    if not value or not value.strip():
        raise RuntimeError(f"Configure {name} en {ENV_PATH}")
    return value.strip()


def required_bool(name: str) -> bool:
    value = required_env(name).lower()
    if value not in {"true", "false"}:
        raise RuntimeError(f"{name} debe ser true o false en {ENV_PATH}")
    return value == "true"


# Debe apuntar a la misma base SQL Server usada por Gestión de Usuarios y CRM.
DATABASE_URL = required_env("TENSADO_DATABASE_URL")
AUTO_CREATE_TABLES = required_bool("TENSADO_AUTO_CREATE_TABLES")
GESTION_USUARIOS_URL = required_env("GESTION_USUARIOS_URL").rstrip("/")
CRM_URL = required_env("CRM_URL").rstrip("/")
