"""Ponto de entrada da API de Agendamento de Consultas Médicas."""

from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app import services
from app.config import get_settings
from app.database import Base, engine, get_db
from app.models import StatusConsulta
from app.schemas import (
    ConsultaCreate,
    ConsultaOut,
    MedicoCreate,
    MedicoOut,
    PacienteCreate,
    PacienteOut,
)

settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="API de Agendamento de Consultas Médicas",
    description="API REST para cadastro de pacientes e médicos e agendamento de consultas.",
    version=settings.app_version,
    lifespan=lifespan,
)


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


# --------------------------------------------------------------- pacientes
@app.post("/pacientes", response_model=PacienteOut, status_code=201, tags=["Pacientes"])
def criar_paciente(dados: PacienteCreate, db: Session = Depends(get_db)):
    return services.criar_paciente(db, dados)


@app.get("/pacientes", response_model=list[PacienteOut], tags=["Pacientes"])
def listar_pacientes(db: Session = Depends(get_db)):
    return services.listar_pacientes(db)


@app.get("/pacientes/{paciente_id}", response_model=PacienteOut, tags=["Pacientes"])
def obter_paciente(paciente_id: int, db: Session = Depends(get_db)):
    return services.obter_paciente(db, paciente_id)


# ----------------------------------------------------------------- médicos
@app.post("/medicos", response_model=MedicoOut, status_code=201, tags=["Médicos"])
def criar_medico(dados: MedicoCreate, db: Session = Depends(get_db)):
    return services.criar_medico(db, dados)


@app.get("/medicos", response_model=list[MedicoOut], tags=["Médicos"])
def listar_medicos(especialidade: str | None = None, db: Session = Depends(get_db)):
    return services.listar_medicos(db, especialidade)


@app.get("/medicos/{medico_id}", response_model=MedicoOut, tags=["Médicos"])
def obter_medico(medico_id: int, db: Session = Depends(get_db)):
    return services.obter_medico(db, medico_id)


# --------------------------------------------------------------- consultas
@app.post("/consultas", response_model=ConsultaOut, status_code=201, tags=["Consultas"])
def agendar_consulta(dados: ConsultaCreate, db: Session = Depends(get_db)):
    return services.agendar_consulta(db, dados)


@app.get("/consultas", response_model=list[ConsultaOut], tags=["Consultas"])
def listar_consultas(
    medico_id: int | None = None,
    paciente_id: int | None = None,
    status: StatusConsulta | None = None,
    db: Session = Depends(get_db),
):
    return services.listar_consultas(db, medico_id, paciente_id, status)


@app.get("/consultas/{consulta_id}", response_model=ConsultaOut, tags=["Consultas"])
def obter_consulta(consulta_id: int, db: Session = Depends(get_db)):
    return services.obter_consulta(db, consulta_id)
