from datetime import datetime

import pytest

from app.services import RegraNegocioError, validar_horario
from tests.conftest import em, proximo_dia_util, proximo_sabado


def agendar(client, paciente, medico, data_hora):
    return client.post(
        "/consultas",
        json={"paciente_id": paciente["id"], "medico_id": medico["id"], "data_hora": data_hora},
    )


def test_agendar_consulta_com_sucesso(client, paciente, medico):
    resp = agendar(client, paciente, medico, em(proximo_dia_util(), 10))
    assert resp.status_code == 201
    assert resp.json()["status"] == "AGENDADA"


def test_nao_permite_dois_agendamentos_no_mesmo_horario_do_medico(client, paciente, medico):
    horario = em(proximo_dia_util(), 14)
    assert agendar(client, paciente, medico, horario).status_code == 201

    outro = client.post(
        "/pacientes",
        json={
            "nome": "Carlos Pereira",
            "cpf": "98765432100",
            "email": "carlos@email.com",
            "data_nascimento": "1980-02-02",
        },
    ).json()
    resp = agendar(client, outro, medico, horario)
    assert resp.status_code == 409
    assert "médico" in resp.json()["detail"]


def test_nao_permite_agendar_no_passado(client, paciente, medico):
    resp = agendar(client, paciente, medico, "2020-01-06T10:00:00")
    assert resp.status_code == 422


def test_nao_permite_agendar_no_fim_de_semana(client, paciente, medico):
    resp = agendar(client, paciente, medico, em(proximo_sabado(), 10))
    assert resp.status_code == 422


def test_nao_permite_agendar_fora_do_expediente(client, paciente, medico):
    resp = agendar(client, paciente, medico, em(proximo_dia_util(), 19))
    assert resp.status_code == 422


def test_agendar_com_medico_inexistente_retorna_404(client, paciente):
    resp = client.post(
        "/consultas",
        json={"paciente_id": paciente["id"], "medico_id": 42, "data_hora": em(proximo_dia_util(), 9)},
    )
    assert resp.status_code == 404


def test_cancelar_consulta_e_liberar_horario(client, paciente, medico):
    horario = em(proximo_dia_util(), 11)
    consulta = agendar(client, paciente, medico, horario).json()

    resp = client.patch(f"/consultas/{consulta['id']}/cancelar")
    assert resp.status_code == 200
    assert resp.json()["status"] == "CANCELADA"

    # Cancelar novamente não é permitido
    assert client.patch(f"/consultas/{consulta['id']}/cancelar").status_code == 422
    # O horário volta a ficar disponível
    assert agendar(client, paciente, medico, horario).status_code == 201


def test_horarios_disponiveis_exclui_horario_ocupado(client, paciente, medico):
    dia = proximo_dia_util()
    agendar(client, paciente, medico, em(dia, 8))
    resp = client.get(f"/medicos/{medico['id']}/horarios-disponiveis", params={"data": dia.isoformat()})
    assert resp.status_code == 200
    horarios = resp.json()["horarios"]
    assert em(dia, 8) not in horarios
    assert em(dia, 8, 30) in horarios
    assert len(horarios) == 19  # 20 slots de 30 min entre 08h e 18h, menos 1 ocupado


def test_listar_consultas_por_status(client, paciente, medico):
    dia = proximo_dia_util()
    c1 = agendar(client, paciente, medico, em(dia, 9)).json()
    agendar(client, paciente, medico, em(dia, 10))
    client.patch(f"/consultas/{c1['id']}/concluir")

    resp = client.get("/consultas", params={"status": "AGENDADA"})
    assert [c["data_hora"] for c in resp.json()] == [em(dia, 10)]


@pytest.mark.parametrize("minuto", [15, 45])
def test_validar_horario_exige_intervalos_de_30_min(minuto):
    dia = proximo_dia_util()
    with pytest.raises(RegraNegocioError):
        validar_horario(datetime(dia.year, dia.month, dia.day, 10, minuto))


def test_escrita_exige_api_key_quando_configurada(client, com_api_key):
    dados = {"nome": "Dra. Ana Lima", "crm": "CRM-SP-1", "especialidade": "Pediatria"}
    assert client.post("/medicos", json=dados).status_code == 401
    assert client.post("/medicos", json=dados, headers={"X-API-Key": "errada"}).status_code == 401
    resp = client.post("/medicos", json=dados, headers={"X-API-Key": com_api_key})
    assert resp.status_code == 201
    # Leitura continua pública
    assert client.get("/medicos").status_code == 200
