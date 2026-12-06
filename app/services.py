"""Regras de negócio do agendamento de consultas."""

import logging

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Medico, Paciente
from app.schemas import MedicoCreate, PacienteCreate

logger = logging.getLogger("app.services")


class RegraNegocioError(Exception):
    """Violação de uma regra de negócio (HTTP 422)."""


class NaoEncontradoError(Exception):
    """Recurso inexistente (HTTP 404)."""


class ConflitoError(Exception):
    """Conflito com o estado atual (HTTP 409)."""


# ---------------------------------------------------------------- pacientes
def criar_paciente(db: Session, dados: PacienteCreate) -> Paciente:
    if db.scalar(select(Paciente).where(Paciente.cpf == dados.cpf)):
        raise ConflitoError("Já existe um paciente com este CPF")
    paciente = Paciente(**dados.model_dump())
    db.add(paciente)
    db.commit()
    db.refresh(paciente)
    logger.info("Paciente criado", extra={"paciente_id": paciente.id})
    return paciente


def listar_pacientes(db: Session) -> list[Paciente]:
    return list(db.scalars(select(Paciente).order_by(Paciente.nome)))


def obter_paciente(db: Session, paciente_id: int) -> Paciente:
    paciente = db.get(Paciente, paciente_id)
    if not paciente:
        raise NaoEncontradoError(f"Paciente {paciente_id} não encontrado")
    return paciente


# ------------------------------------------------------------------ médicos
def criar_medico(db: Session, dados: MedicoCreate) -> Medico:
    if db.scalar(select(Medico).where(Medico.crm == dados.crm)):
        raise ConflitoError("Já existe um médico com este CRM")
    medico = Medico(**dados.model_dump())
    db.add(medico)
    db.commit()
    db.refresh(medico)
    logger.info("Médico criado", extra={"medico_id": medico.id})
    return medico


def listar_medicos(db: Session, especialidade: str | None = None) -> list[Medico]:
    stmt = select(Medico).order_by(Medico.nome)
    if especialidade:
        stmt = stmt.where(Medico.especialidade.ilike(especialidade))
    return list(db.scalars(stmt))


def obter_medico(db: Session, medico_id: int) -> Medico:
    medico = db.get(Medico, medico_id)
    if not medico:
        raise NaoEncontradoError(f"Médico {medico_id} não encontrado")
    return medico
