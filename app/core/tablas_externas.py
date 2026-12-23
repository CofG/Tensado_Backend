"""Tablas que administra Gestión de Usuarios y CRM; Tensado nunca las crea."""
from sqlalchemy import Column, Integer, Table

from Sistema_Tensado.app.core.database import Base


usuarios_externos = Table(
    "usuarios", Base.metadata, Column("usuario_id", Integer, primary_key=True), schema="dbo", extend_existing=True
)
oportunidades_externas = Table(
    "oportunidades", Base.metadata, Column("id", Integer, primary_key=True), schema="dbo", extend_existing=True
)
