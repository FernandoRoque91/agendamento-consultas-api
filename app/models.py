"""Modelos de persistência."""

import enum
from datetime import date, datetime

from sqlalchemy import Date, DateTime, Enum, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class StatusConsulta(enum.StrEnum):
    AGENDADA = "AGENDADA"
    CANCELADA = "CANCELADA"
    REALIZADA = "REALIZADA"


class Paciente(Base):
    __tablename__ = "pacientes"

    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(120))
    cpf: Mapped[str] = mapped_column(String(11), unique=True, index=True)
    email: Mapped[str] = mapped_column(String(120))
    telefone: Mapped[str | None] = mapped_column(String(20), nullable=True)
    data_nascimento: Mapped[date] = mapped_column(Date)
    criado_em: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    consultas: Mapped[list["Consulta"]] = relationship(back_populates="paciente")


class Medico(Base):
    __tablename__ = "medicos"

    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(120))
    crm: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    especialidade: Mapped[str] = mapped_column(String(80), index=True)
    criado_em: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    consultas: Mapped[list["Consulta"]] = relationship(back_populates="medico")


class Consulta(Base):
    __tablename__ = "consultas"

    id: Mapped[int] = mapped_column(primary_key=True)
    paciente_id: Mapped[int] = mapped_column(ForeignKey("pacientes.id"), index=True)
    medico_id: Mapped[int] = mapped_column(ForeignKey("medicos.id"), index=True)
    data_hora: Mapped[datetime] = mapped_column(DateTime, index=True)
    status: Mapped[StatusConsulta] = mapped_column(
        Enum(StatusConsulta), default=StatusConsulta.AGENDADA
    )
    observacoes: Mapped[str | None] = mapped_column(String(500), nullable=True)
    criado_em: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    paciente: Mapped[Paciente] = relationship(back_populates="consultas")
    medico: Mapped[Medico] = relationship(back_populates="consultas")
