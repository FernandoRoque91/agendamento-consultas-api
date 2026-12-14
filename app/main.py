"""Ponto de entrada da API de Agendamento de Consultas Médicas."""

import logging
import secrets
import time
import uuid
from contextlib import asynccontextmanager
from datetime import date

from fastapi import Depends, FastAPI, HTTPException, Query, Request, Security, status
from fastapi.responses import JSONResponse
from fastapi.security import APIKeyHeader
from prometheus_fastapi_instrumentator import Instrumentator
from sqlalchemy import text
from sqlalchemy.orm import Session

from app import services
from app.config import get_settings
from app.database import Base, engine, get_db
from app.logging_config import configure_logging
from app.models import StatusConsulta
from app.schemas import (
    ConsultaCreate,
    ConsultaOut,
    HealthOut,
    HorariosDisponiveisOut,
    MedicoCreate,
    MedicoOut,
    PacienteCreate,
    PacienteOut,
)

settings = get_settings()
configure_logging(settings.log_level)
logger = logging.getLogger("app")


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    logger.info(
        "Aplicação iniciada",
        extra={"versao": settings.app_version, "ambiente": settings.app_env},
    )
    yield
    logger.info("Aplicação finalizada")


app = FastAPI(
    title="API de Agendamento de Consultas Médicas",
    description="API REST para cadastro de pacientes e médicos e agendamento de consultas.",
    version=settings.app_version,
    lifespan=lifespan,
)

# Métricas Prometheus em /metrics (observabilidade).
Instrumentator(excluded_handlers=["/metrics", "/health.*"]).instrument(app).expose(
    app, include_in_schema=False
)


# ---------------------------------------------------------------- segurança
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


def exigir_api_key(api_key: str | None = Security(api_key_header)) -> None:
    """Protege rotas de escrita quando a variável API_KEY está definida."""
    esperado = get_settings().api_key
    if esperado is None:
        return
    if api_key is None or not secrets.compare_digest(api_key, esperado):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "API key inválida ou ausente")


# --------------------------------------------------------- logs de request
@app.middleware("http")
async def log_requests(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex[:12]
    inicio = time.perf_counter()
    try:
        response = await call_next(request)
    except Exception:
        logger.exception(
            "Erro não tratado",
            extra={"request_id": request_id, "method": request.method, "path": request.url.path},
        )
        response = JSONResponse({"detail": "Erro interno do servidor"}, status_code=500)
    duracao_ms = round((time.perf_counter() - inicio) * 1000, 2)
    response.headers["X-Request-ID"] = request_id
    nivel = logging.ERROR if response.status_code >= 500 else (
        logging.WARNING if response.status_code >= 400 else logging.INFO
    )
    logger.log(
        nivel,
        "request",
        extra={
            "request_id": request_id,
            "method": request.method,
            "path": request.url.path,
            "status_code": response.status_code,
            "duration_ms": duracao_ms,
        },
    )
    return response


# ------------------------------------------------- tratamento de exceções
@app.exception_handler(services.NaoEncontradoError)
async def _nao_encontrado(_: Request, exc: services.NaoEncontradoError):
    return JSONResponse({"detail": str(exc)}, status_code=404)


@app.exception_handler(services.ConflitoError)
async def _conflito(_: Request, exc: services.ConflitoError):
    return JSONResponse({"detail": str(exc)}, status_code=409)


@app.exception_handler(services.RegraNegocioError)
async def _regra(_: Request, exc: services.RegraNegocioError):
    return JSONResponse({"detail": str(exc)}, status_code=422)


# ------------------------------------------------------------------- saúde
@app.get("/health", response_model=HealthOut, response_model_exclude_none=True, tags=["Monitoramento"])
def health():
    """Liveness: a aplicação está no ar."""
    return HealthOut(status="ok", versao=settings.app_version, ambiente=settings.app_env)


@app.get("/health/ready", response_model=HealthOut, tags=["Monitoramento"])
def readiness(db: Session = Depends(get_db)):
    """Readiness: a aplicação consegue acessar o banco de dados."""
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        logger.exception("Falha no readiness check: banco indisponível")
        return JSONResponse(
            HealthOut(
                status="erro",
                versao=settings.app_version,
                ambiente=settings.app_env,
                banco_de_dados="indisponivel",
            ).model_dump(),
            status_code=503,
        )
    return HealthOut(
        status="ok", versao=settings.app_version, ambiente=settings.app_env, banco_de_dados="ok"
    )


# --------------------------------------------------------------- pacientes
escrita = [Depends(exigir_api_key)]


@app.post("/pacientes", response_model=PacienteOut, status_code=201, tags=["Pacientes"],
          dependencies=escrita)
def criar_paciente(dados: PacienteCreate, db: Session = Depends(get_db)):
    return services.criar_paciente(db, dados)


@app.get("/pacientes", response_model=list[PacienteOut], tags=["Pacientes"])
def listar_pacientes(db: Session = Depends(get_db)):
    return services.listar_pacientes(db)


@app.get("/pacientes/{paciente_id}", response_model=PacienteOut, tags=["Pacientes"])
def obter_paciente(paciente_id: int, db: Session = Depends(get_db)):
    return services.obter_paciente(db, paciente_id)


# ----------------------------------------------------------------- médicos
@app.post("/medicos", response_model=MedicoOut, status_code=201, tags=["Médicos"],
          dependencies=escrita)
def criar_medico(dados: MedicoCreate, db: Session = Depends(get_db)):
    return services.criar_medico(db, dados)


@app.get("/medicos", response_model=list[MedicoOut], tags=["Médicos"])
def listar_medicos(especialidade: str | None = None, db: Session = Depends(get_db)):
    return services.listar_medicos(db, especialidade)


@app.get("/medicos/{medico_id}", response_model=MedicoOut, tags=["Médicos"])
def obter_medico(medico_id: int, db: Session = Depends(get_db)):
    return services.obter_medico(db, medico_id)


@app.get("/medicos/{medico_id}/horarios-disponiveis", response_model=HorariosDisponiveisOut,
         tags=["Médicos"])
def horarios_disponiveis(
    medico_id: int,
    data: date = Query(description="Dia no formato AAAA-MM-DD"),
    db: Session = Depends(get_db),
):
    horarios = services.horarios_disponiveis(db, medico_id, data)
    return HorariosDisponiveisOut(medico_id=medico_id, data=data, horarios=horarios)


# --------------------------------------------------------------- consultas
@app.post("/consultas", response_model=ConsultaOut, status_code=201, tags=["Consultas"],
          dependencies=escrita)
def agendar_consulta(dados: ConsultaCreate, db: Session = Depends(get_db)):
    return services.agendar_consulta(db, dados)


@app.get("/consultas", response_model=list[ConsultaOut], tags=["Consultas"])
def listar_consultas(
    medico_id: int | None = None,
    paciente_id: int | None = None,
    status: StatusConsulta | None = None,
    data: date | None = None,
    db: Session = Depends(get_db),
):
    return services.listar_consultas(db, medico_id, paciente_id, status, data)


@app.get("/consultas/{consulta_id}", response_model=ConsultaOut, tags=["Consultas"])
def obter_consulta(consulta_id: int, db: Session = Depends(get_db)):
    return services.obter_consulta(db, consulta_id)


@app.patch("/consultas/{consulta_id}/cancelar", response_model=ConsultaOut, tags=["Consultas"],
           dependencies=escrita)
def cancelar_consulta(consulta_id: int, db: Session = Depends(get_db)):
    return services.cancelar_consulta(db, consulta_id)


@app.patch("/consultas/{consulta_id}/concluir", response_model=ConsultaOut, tags=["Consultas"],
           dependencies=escrita)
def concluir_consulta(consulta_id: int, db: Session = Depends(get_db)):
    return services.concluir_consulta(db, consulta_id)
