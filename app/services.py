"""Regras de negócio do agendamento de consultas."""

import logging
from datetime import date, datetime, time, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import Consulta, Medico, Paciente, StatusConsulta
from app.schemas import ConsultaCreate, MedicoCreate, PacienteCreate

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


# ---------------------------------------------------------------- consultas
def validar_horario(data_hora: datetime, agora: datetime | None = None) -> None:
    """Valida as regras de horário de uma consulta.

    - não pode ser no passado;
    - somente de segunda a sexta-feira;
    - dentro do horário de funcionamento da clínica;
    - deve começar em um slot válido (ex.: :00 ou :30 para consultas de 30 min).
    """
    s = get_settings()
    agora = agora or datetime.now()
    data_hora = data_hora.replace(tzinfo=None)

    if data_hora <= agora:
        raise RegraNegocioError("A consulta deve ser agendada para uma data futura")
    if data_hora.weekday() >= 5:
        raise RegraNegocioError("Consultas só podem ser agendadas de segunda a sexta-feira")

    inicio = time(s.hora_abertura)
    ultimo_inicio = (
        datetime.combine(data_hora.date(), time(s.hora_fechamento))
        - timedelta(minutes=s.duracao_consulta_min)
    ).time()
    if not (inicio <= data_hora.time() <= ultimo_inicio):
        raise RegraNegocioError(
            f"Horário fora do expediente ({s.hora_abertura:02d}h às {s.hora_fechamento:02d}h)"
        )
    if data_hora.minute % s.duracao_consulta_min != 0 or data_hora.second or data_hora.microsecond:
        raise RegraNegocioError(
            f"O horário deve iniciar em intervalos de {s.duracao_consulta_min} minutos"
        )


def _horario_ocupado(db: Session, data_hora: datetime, *, medico_id=None, paciente_id=None) -> bool:
    stmt = select(Consulta.id).where(
        Consulta.data_hora == data_hora, Consulta.status == StatusConsulta.AGENDADA
    )
    if medico_id is not None:
        stmt = stmt.where(Consulta.medico_id == medico_id)
    if paciente_id is not None:
        stmt = stmt.where(Consulta.paciente_id == paciente_id)
    return db.scalar(stmt) is not None


def agendar_consulta(db: Session, dados: ConsultaCreate) -> Consulta:
    obter_paciente(db, dados.paciente_id)
    obter_medico(db, dados.medico_id)

    data_hora = dados.data_hora.replace(tzinfo=None)
    validar_horario(data_hora)

    if _horario_ocupado(db, data_hora, medico_id=dados.medico_id):
        raise ConflitoError("O médico já possui consulta agendada neste horário")
    
    if _horario_ocupado(db, data_hora, paciente_id=dados.paciente_id):
        raise ConflitoError("O paciente já possui consulta agendada neste horário")

    consulta = Consulta(
        paciente_id=dados.paciente_id,
        medico_id=dados.medico_id,
        data_hora=data_hora,
        observacoes=dados.observacoes,
        status=StatusConsulta.AGENDADA,
    )
    db.add(consulta)
    db.commit()
    db.refresh(consulta)
    logger.info(
        "Consulta agendada",
        extra={"consulta_id": consulta.id, "medico_id": consulta.medico_id},
    )
    return consulta


def listar_consultas(
    db: Session,
    medico_id: int | None = None,
    paciente_id: int | None = None,
    status: StatusConsulta | None = None,
    data: date | None = None,
) -> list[Consulta]:
    stmt = select(Consulta).order_by(Consulta.data_hora)

    if medico_id is not None:
        stmt = stmt.where(Consulta.medico_id == medico_id)

    if paciente_id is not None:
        stmt = stmt.where(Consulta.paciente_id == paciente_id)

    if status is not None:
        stmt = stmt.where(Consulta.status == status)

    if data is not None:
        stmt = stmt.where(
            Consulta.data_hora >= datetime.combine(data, time.min),
            Consulta.data_hora <= datetime.combine(data, time.max),
        )

    return list(db.scalars(stmt))

def obter_consulta(db: Session, consulta_id: int) -> Consulta:
    consulta = db.get(Consulta, consulta_id)
    if not consulta:
        raise NaoEncontradoError(f"Consulta {consulta_id} não encontrada")
    return consulta


def _alterar_status(db: Session, consulta_id: int, novo: StatusConsulta) -> Consulta:
    consulta = obter_consulta(db, consulta_id)
    if consulta.status != StatusConsulta.AGENDADA:
        raise RegraNegocioError(
            f"Somente consultas AGENDADAS podem ser alteradas (status atual: {consulta.status.value})"
        )
    consulta.status = novo
    db.commit()
    db.refresh(consulta)
    logger.info("Status da consulta alterado", extra={"consulta_id": consulta.id, "status": novo.value})
    return consulta


def cancelar_consulta(db: Session, consulta_id: int) -> Consulta:
    return _alterar_status(db, consulta_id, StatusConsulta.CANCELADA)


def concluir_consulta(db: Session, consulta_id: int) -> Consulta:
    return _alterar_status(db, consulta_id, StatusConsulta.REALIZADA)


def horarios_disponiveis(
    db: Session, medico_id: int, dia: date, agora: datetime | None = None
) -> list[datetime]:
    obter_medico(db, medico_id)
    s = get_settings()
    agora = agora or datetime.now()
    if dia.weekday() >= 5:
        return []

    ocupados = set(
        db.scalars(
            select(Consulta.data_hora).where(
                Consulta.medico_id == medico_id,
                Consulta.status == StatusConsulta.AGENDADA,
                Consulta.data_hora >= datetime.combine(dia, time.min),
                Consulta.data_hora <= datetime.combine(dia, time.max),
            )
        )
    )
    slot = datetime.combine(dia, time(s.hora_abertura))
    fim = datetime.combine(dia, time(s.hora_fechamento))
    passo = timedelta(minutes=s.duracao_consulta_min)
    livres = []
    while slot + passo <= fim:
        if slot > agora and slot not in ocupados:
            livres.append(slot)
        slot += passo
    return livres
