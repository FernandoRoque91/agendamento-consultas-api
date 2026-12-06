import os

# Banco em memória isolado para os testes (definido antes de importar a app).
os.environ["DATABASE_URL"] = "sqlite://"
os.environ.pop("API_KEY", None)

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.database import Base, engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(autouse=True)
def banco_limpo():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture
def paciente(client):
    resp = client.post(
        "/pacientes",
        json={
            "nome": "Maria Silva",
            "cpf": "123.456.789-01",
            "email": "maria@email.com",
            "telefone": "11999990000",
            "data_nascimento": "1990-05-20",
        },
    )
    assert resp.status_code == 201
    return resp.json()


@pytest.fixture
def medico(client):
    resp = client.post(
        "/medicos",
        json={"nome": "Dr. João Souza", "crm": "CRM-SP-123456", "especialidade": "Cardiologia"},
    )
    assert resp.status_code == 201
    return resp.json()
