def test_health_retorna_ok(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    corpo = resp.json()
    assert corpo["status"] == "ok"
    assert "versao" in corpo


def test_readiness_verifica_banco(client):
    resp = client.get("/health/ready")
    assert resp.status_code == 200
    assert resp.json()["banco_de_dados"] == "ok"


def test_resposta_contem_request_id(client):
    resp = client.get("/health", headers={"X-Request-ID": "abc123"})
    assert resp.headers["X-Request-ID"] == "abc123"


def test_metricas_prometheus_expostas(client):
    client.get("/pacientes")
    resp = client.get("/metrics")
    assert resp.status_code == 200
    assert "http_requests_total" in resp.text
