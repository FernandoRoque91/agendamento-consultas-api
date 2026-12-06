"""Configuração da aplicação lida de variáveis de ambiente (12-factor)."""

import os
from dataclasses import dataclass
from functools import lru_cache


@dataclass(frozen=True)
class Settings:
    app_name: str
    app_env: str
    app_version: str
    database_url: str
    log_level: str
    api_key: str | None
    hora_abertura: int
    hora_fechamento: int
    duracao_consulta_min: int


@lru_cache
def get_settings() -> Settings:
    return Settings(
        app_name=os.getenv("APP_NAME", "agendamento-consultas-api"),
        app_env=os.getenv("APP_ENV", "development"),
        app_version=os.getenv("APP_VERSION", "dev"),
        database_url=os.getenv("DATABASE_URL", "sqlite:///./data/agendamentos.db"),
        log_level=os.getenv("LOG_LEVEL", "INFO").upper(),
        # Se definida, as rotas de escrita exigem o header X-API-Key.
        api_key=os.getenv("API_KEY") or None,
        hora_abertura=int(os.getenv("HORA_ABERTURA", "8")),
        hora_fechamento=int(os.getenv("HORA_FECHAMENTO", "18")),
        duracao_consulta_min=int(os.getenv("DURACAO_CONSULTA_MIN", "30")),
    )
