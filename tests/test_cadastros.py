def test_criar_paciente_normaliza_cpf(paciente):
    assert paciente["id"] > 0
    assert paciente["cpf"] == "12345678901"


def test_paciente_com_cpf_invalido_retorna_422(client):
    resp = client.post(
        "/pacientes",
        json={
            "nome": "José",
            "cpf": "123",
            "email": "jose@email.com",
            "data_nascimento": "1985-01-01",
        },
    )
    assert resp.status_code == 422


def test_paciente_com_cpf_duplicado_retorna_409(client, paciente):
    resp = client.post(
        "/pacientes",
        json={
            "nome": "Outra Pessoa",
            "cpf": "12345678901",
            "email": "outra@email.com",
            "data_nascimento": "1970-01-01",
        },
    )
    assert resp.status_code == 409


def test_paciente_inexistente_retorna_404(client):
    assert client.get("/pacientes/999").status_code == 404


def test_listar_medicos_filtrando_especialidade(client, medico):
    client.post(
        "/medicos",
        json={"nome": "Dra. Ana Lima", "crm": "CRM-SP-999999", "especialidade": "Pediatria"},
    )
    resp = client.get("/medicos", params={"especialidade": "cardiologia"})
    assert resp.status_code == 200
    nomes = [m["nome"] for m in resp.json()]
    assert nomes == ["Dr. João Souza"]
