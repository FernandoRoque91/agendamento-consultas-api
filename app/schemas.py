"""Schemas de entrada e saída da API (Pydantic)."""

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.models import StatusConsulta


class PacienteCreate(BaseModel):
    nome: str = Field(min_length=3, max_length=120, examples=["Maria Silva"])
    cpf: str = Field(examples=["12345678901"], description="11 dígitos, sem pontuação")
    email: EmailStr = Field(examples=["maria@email.com"])
    telefone: str | None = Field(default=None, max_length=20, examples=["11999990000"])
    data_nascimento: date = Field(examples=["1990-05-20"])

    @field_validator("cpf")
    @classmethod
    def validar_cpf(cls, v: str) -> str:
        digitos = "".join(c for c in v if c.isdigit())
        if len(digitos) != 11:
            raise ValueError("CPF deve conter 11 dígitos")
        return digitos

    @field_validator("data_nascimento")
    @classmethod
    def validar_nascimento(cls, v: date) -> date:
        if v > date.today():
            raise ValueError("Data de nascimento não pode estar no futuro")
        return v


class PacienteOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    nome: str
    cpf: str
    email: str
    telefone: str | None
    data_nascimento: date


class MedicoCreate(BaseModel):
    nome: str = Field(min_length=3, max_length=120, examples=["Dr. João Souza"])
    crm: str = Field(min_length=4, max_length=20, examples=["CRM-SP-123456"])
    especialidade: str = Field(min_length=3, max_length=80, examples=["Cardiologia"])


class MedicoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    nome: str
    crm: str
    especialidade: str


class ConsultaCreate(BaseModel):
    paciente_id: int = Field(gt=0)
    medico_id: int = Field(gt=0)
    data_hora: datetime = Field(examples=["2027-03-15T10:00:00"])
    observacoes: str | None = Field(default=None, max_length=500)


class ConsultaOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    paciente_id: int
    medico_id: int
    data_hora: datetime
    status: StatusConsulta
    observacoes: str | None


class HorariosDisponiveisOut(BaseModel):
    medico_id: int
    data: date
    horarios: list[datetime]


class HealthOut(BaseModel):
    status: str
    versao: str
    ambiente: str
    banco_de_dados: str | None = None
