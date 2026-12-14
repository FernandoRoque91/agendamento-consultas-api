# API de Agendamento de Consultas Médicas

[![CI/CD](https://github.com/FernandoRoque91/agendamento-consultas-api/actions/workflows/ci-cd.yml/badge.svg)](https://github.com/FernandoRoque91/agendamento-consultas-api/actions/workflows/ci-cd.yml)

Projeto Final da disciplina Integração DevOps. É uma API REST para cadastrar pacientes e médicos e agendar consultas. O foco do trabalho é o processo em volta da aplicação: versionamento, integração contínua, testes, geração da imagem Docker, deploy, segurança e monitoramento.

## Integrantes

- Fernando Roque
- Henrique Baylo

## Sumário

1. [Sobre a aplicação](#1-sobre-a-aplicação)
2. [Tecnologias](#2-tecnologias)
3. [Como executar](#3-como-executar)
4. [Branches e commits](#4-branches-e-commits)
5. [Pipeline de CI/CD](#5-pipeline-de-cicd)
6. [Testes](#6-testes)
7. [Imagem Docker (artefato)](#7-imagem-docker-artefato)
8. [Deploy, atualização e rollback](#8-deploy-atualização-e-rollback)
9. [Infraestrutura e configuração](#9-infraestrutura-e-configuração)
10. [Segurança](#10-segurança)
11. [Monitoramento](#11-monitoramento)
12. [Evidências do pipeline](#12-evidências-do-pipeline)

## 1. Sobre a aplicação

A ideia é resolver um problema comum em clínicas pequenas: conflitos na agenda. A API não deixa marcar duas consultas no mesmo horário para o mesmo médico, nem consultas fora do expediente ou em datas que já passaram.

Funcionalidades:

- cadastro de pacientes, com CPF validado e único;
- cadastro de médicos, com CRM único e filtro por especialidade;
- agendamento de consultas, seguindo estas regras:
  - a data precisa ser futura;
  - só de segunda a sexta, das 8h às 18h (configurável);
  - horários de 30 em 30 minutos;
  - médico e paciente não podem ter duas consultas no mesmo horário;
- cancelamento e conclusão de consultas (só consultas com status `AGENDADA` podem mudar);
- consulta dos horários livres de um médico em um dia;
- health check, métricas para o Prometheus e logs em JSON.

### Endpoints

| Método | Rota | Descrição |
|--------|------|-----------|
| GET | `/health` | Verifica se a aplicação está no ar e mostra a versão |
| GET | `/health/ready` | Verifica se a aplicação consegue acessar o banco |
| GET | `/metrics` | Métricas no formato do Prometheus |
| POST | `/pacientes` | Cadastra paciente (*) |
| GET | `/pacientes`, `/pacientes/{id}` | Lista e detalha pacientes |
| POST | `/medicos` | Cadastra médico (*) |
| GET | `/medicos?especialidade=`, `/medicos/{id}` | Lista e detalha médicos |
| GET | `/medicos/{id}/horarios-disponiveis?data=AAAA-MM-DD` | Horários livres do médico no dia |
| POST | `/consultas` | Agenda consulta (*) |
| GET | `/consultas?medico_id=&paciente_id=&status=&data=`, `/consultas/{id}` | Lista e detalha consultas |
| PATCH | `/consultas/{id}/cancelar` | Cancela consulta (*) |
| PATCH | `/consultas/{id}/concluir` | Marca consulta como realizada (*) |

(*) Se a variável `API_KEY` estiver definida, essas rotas exigem o header `X-API-Key`.

A documentação interativa (Swagger) fica em http://localhost:8000/docs.

## 2. Tecnologias

- **Aplicação:** Python 3.13, FastAPI, Pydantic e SQLAlchemy
- **Banco:** SQLite (pode ser trocado pela variável `DATABASE_URL`)
- **Testes:** pytest e pytest-cov
- **Lint:** ruff
- **Segurança:** pip-audit, bandit, Grype, Dependabot e GitHub Secrets
- **Contêineres:** Docker e Docker Compose
- **CI/CD:** GitHub Actions e GitHub Container Registry (GHCR)
- **Monitoramento:** logs em JSON, health checks e Prometheus

## 3. Como executar

### Com Docker Compose

```bash
cp .env.example .env
docker compose up -d --build
curl http://localhost:8000/health
```

Para subir junto o Prometheus (http://localhost:9090):

```bash
docker compose --profile monitoring up -d --build
```

### Com a imagem publicada

```bash
docker run -d -p 8000:8000 ghcr.io/FernandoRoque91/agendamento-consultas-api:latest
```

### Sem Docker

```bash
python -m venv .venv
source .venv/bin/activate        # no Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload
```

### Testando a API

Pelo Swagger (http://localhost:8000/docs) ou com curl:

```bash
curl -X POST localhost:8000/medicos -H "Content-Type: application/json" \
  -d '{"nome":"Dr. João Souza","crm":"CRM-SP-123456","especialidade":"Cardiologia"}'

curl -X POST localhost:8000/pacientes -H "Content-Type: application/json" \
  -d '{"nome":"Maria Silva","cpf":"12345678901","email":"maria@email.com","data_nascimento":"1990-05-20"}'

curl "localhost:8000/medicos/1/horarios-disponiveis?data=2027-03-15"

curl -X POST localhost:8000/consultas -H "Content-Type: application/json" \
  -d '{"paciente_id":1,"medico_id":1,"data_hora":"2027-03-15T10:00:00"}'

curl -X PATCH localhost:8000/consultas/1/cancelar
```

Se o mesmo `POST /consultas` for enviado duas vezes, a segunda resposta é `409`, porque o horário já está ocupado. Se a `API_KEY` estiver definida, adicione `-H "X-API-Key: <chave>"` nas requisições de escrita.

## 4. Branches e commits

Usamos o **GitHub Flow**:

- a `main` sempre tem uma versão que funciona e é protegida: só recebe código por Pull Request, depois que o pipeline passa;
- cada alteração é feita em uma branch própria, criada a partir da `main`:
  - `feature/...` para funcionalidades;
  - `fix/...` para correções;
  - `ci/...`, `build/...` e `docs/...` para pipeline, Docker e documentação;
- o outro integrante revisa o Pull Request antes do merge;
- as versões são marcadas com tags no formato `vX.Y.Z`. Cada tag gera uma imagem com o mesmo número.

Escolhemos o GitHub Flow em vez do GitFlow porque ele é mais simples para uma dupla e combina com entrega contínua: o que está na `main` pode ir para produção.

As mensagens de commit seguem o padrão Conventional Commits (`feat:`, `fix:`, `test:`, `ci:`, `build:`, `docs:`, `chore:`).

Para proteger a `main`, vá em Settings > Branches > Add rule e marque:
- "Require a pull request before merging";
- "Require status checks to pass", com os jobs do pipeline como obrigatórios.

## 5. Pipeline de CI/CD

Arquivo: [.github/workflows/ci-cd.yml](.github/workflows/ci-cd.yml)

Roda em push na `main`, em Pull Requests para a `main`, em tags `v*.*.*` e manualmente.

| Job | O que faz | Etapa |
|-----|-----------|-------|
| `test` | checkout, instalação do Python e das dependências, lint com ruff, verificação de compilação, testes com pytest e cobertura, resumo dos testes e upload dos relatórios | Build e teste |
| `security` | pip-audit (dependências com vulnerabilidades conhecidas) e bandit (análise do código) | Teste |
| `build` | build da imagem Docker, smoke test (sobe o contêiner e chama a API), varredura da imagem com Grype e publicação no GHCR | Entrega |
| `deploy-staging` | baixa a imagem publicada, faz o deploy com `scripts/deploy.sh` e confere se a versão certa está respondendo | Implantação |

`test` e `security` rodam em paralelo. `build` só roda se os dois passarem, e `deploy-staging` só roda depois do `build`, em push na `main` ou em tag. Em Pull Requests, a imagem é construída e testada, mas não é publicada.

Quando um teste falha, o pytest termina com erro, o job `test` fica vermelho e nada é publicado nem implantado.

## 6. Testes

São 22 testes em [tests/](tests/), escritos com pytest. Cada teste usa um banco SQLite em memória, criado do zero.

- `test_health.py`: health checks, header `X-Request-ID` e métricas
- `test_cadastros.py`:
  - criação de paciente;
  - CPF inválido (422) e CPF duplicado (409);
  - paciente inexistente (404);
  - filtro de médicos por especialidade.
- `test_consultas.py`:
  - agendamento com sucesso e conflito de horário;
  - data passada, fim de semana e horário fora do expediente;
  - cancelamento liberando o horário;
  - horários disponíveis e filtro por status;
  - filtro de consultas por data;
  - intervalo de 30 minutos e exigência da API key.

```bash
pytest
pytest --cov --cov-report=term-missing
ruff check .
```

## 7. Imagem Docker (artefato)

O artefato do pipeline é uma imagem Docker publicada no GitHub Container Registry: `ghcr.io/FernandoRoque91/agendamento-consultas-api`. Ela aparece na aba Packages do repositório.

Sobre o [Dockerfile](Dockerfile):
- tem dois estágios: as dependências são instaladas no primeiro, e a imagem final leva só o necessário;
- usa a base `python:3.13-slim`;
- roda com um usuário sem privilégios de root;
- tem `HEALTHCHECK`.

Tags geradas:

| Evento | Tags |
|--------|------|
| push na `main` | `sha-<commit>` e `latest` |
| tag `v1.2.0` | `1.2.0`, `1.2` e `sha-<commit>` |
| Pull Request | nenhuma (a imagem não é publicada) |

A versão também fica gravada dentro da imagem (variável `APP_VERSION` e label `org.opencontainers.image.version`) e aparece na resposta do `/health`. Assim dá para saber qual versão está rodando.

```bash
docker pull ghcr.io/FernandoRoque91/agendamento-consultas-api:1.0.0
docker run -d -p 8000:8000 ghcr.io/FernandoRoque91/agendamento-consultas-api:1.0.0
curl localhost:8000/health
```

## 8. Deploy, atualização e rollback

O deploy é feito com Docker Compose, trocando apenas a tag da imagem. Nada é compilado no servidor: roda exatamente a imagem que passou pelo pipeline.

- **Staging:** automático, feito pelo pipeline a cada push na `main` ou tag nova.
- **Produção:** feito com os scripts da pasta `scripts/`.

```bash
cp .env.example .env               # ajustar API_IMAGE e API_KEY
./scripts/deploy.sh 1.0.0          # implanta a versão 1.0.0
./scripts/deploy.sh 1.1.0          # atualiza para a 1.1.0
./scripts/rollback.sh              # volta para a versão anterior
./scripts/rollback.sh 1.0.0        # ou para uma versão específica
```

O `deploy.sh` faz o seguinte:
1. baixa a imagem;
2. recria o contêiner com a nova tag (os dados ficam no volume `dados` e não se perdem);
3. espera o `/health/ready` responder.

Se a nova versão não subir, o script volta sozinho para a versão anterior. O histórico de deploys fica em `.deploy/history.log`.

No Windows, os scripts rodam pelo Git Bash ou pelo WSL. Para testar com imagens locais, sem baixar do GHCR, use `SKIP_PULL=1`.

Para lançar uma nova versão:

```bash
git checkout main && git pull
git tag -a v1.1.0 -m "Versão 1.1.0"
git push origin v1.1.0
```

## 9. Infraestrutura e configuração

Para rodar, é preciso:
- Docker com Docker Compose v2;
- acesso ao GHCR, para baixar a imagem.

Para desenvolver sem Docker, basta Python 3.12 ou mais novo.

A configuração vem de variáveis de ambiente. O modelo está em [.env.example](.env.example):

| Variável | Padrão | Descrição |
|----------|--------|-----------|
| `APP_ENV` | `development` | Nome do ambiente |
| `LOG_LEVEL` | `INFO` | Nível dos logs |
| `DATABASE_URL` | `sqlite:///./data/agendamentos.db` | Conexão com o banco |
| `API_KEY` | vazio | Se definida, protege as rotas de escrita |
| `HORA_ABERTURA` / `HORA_FECHAMENTO` | `8` / `18` | Horário de funcionamento |
| `DURACAO_CONSULTA_MIN` | `30` | Duração de cada consulta |
| `API_IMAGE` / `API_TAG` | | Imagem e versão usadas no deploy |

O [docker-compose.yml](docker-compose.yml) define o serviço da API, o volume do banco e o Prometheus (perfil `monitoring`). Com ele, o ambiente sobe igual em qualquer máquina que tenha Docker.

## 10. Segurança

- **Segredos fora do repositório:**
  - o `.env` está no `.gitignore`, e só o `.env.example`, sem valores reais, vai para o Git;
  - a publicação no GHCR usa o `GITHUB_TOKEN`;
  - a chave da API em staging fica no secret `STAGING_API_KEY` (Settings > Environments > staging).
- **Permissões mínimas no pipeline:** por padrão, o token só tem permissão de leitura. Só o job de build pode publicar pacotes.
- **pip-audit:** o pipeline falha se alguma dependência tiver vulnerabilidade conhecida.
- **bandit:** procura padrões inseguros no código Python.
- **Grype:** analisa a imagem final e falha se houver vulnerabilidade crítica que já tenha correção.
- **Dependabot:** abre Pull Requests toda semana para atualizar as dependências, a imagem base e as actions.
- **Imagem e contêiner:**
  - imagem enxuta, executada sem root;
  - no Compose, o contêiner roda com sistema de arquivos somente leitura, sem capabilities extras e com `no-new-privileges`.
- **API key:** as rotas de escrita podem ser protegidas por chave. A comparação é feita com `secrets.compare_digest`, o que evita ataques de tempo.
- **Validação de entrada:** o Pydantic rejeita dados inválidos (CPF, e-mail, datas) com status 422.

Com essas verificações no pipeline, uma dependência vulnerável ou um trecho de código inseguro bloqueia o merge, do mesmo jeito que um teste quebrado.

## 11. Monitoramento

- **Health checks:** `/health` diz se a aplicação está no ar. `/health/ready` também testa o banco e retorna 503 se ele estiver indisponível. Os dois são usados pelo `HEALTHCHECK` do Docker, pelo script de deploy e pelo pipeline.
- **Logs em JSON:** saem no stdout, com `request_id`, método, rota, status e tempo de resposta. Respostas 4xx são registradas como `WARNING`. Respostas 5xx são registradas como `ERROR`, com o stack trace.
- **Rastreamento:** o header `X-Request-ID` volta em todas as respostas, o que ajuda a achar a requisição nos logs.
- **Métricas:** ficam em `/metrics`, e o Prometheus pode subir pelo Compose.

Como perceber uma falha depois do deploy:

```bash
docker compose ps                                   # contêiner aparece como "unhealthy"
curl -i localhost:8000/health/ready                 # 503 se o banco estiver fora
docker compose logs api | grep '"level": "ERROR"'   # erros com stack trace
```

No Prometheus:
- `up{job="agendamento-api"}` vale 0 quando a API está fora do ar;
- `sum(rate(http_requests_total{status="5xx"}[5m]))` mostra a taxa de erros.

## 12. Evidências do pipeline

| Execução | Link | Descrição |
|----------|------|-----------|
| Sucesso | [execução](https://github.com/FernandoRoque91/agendamento-consultas-api/actions/runs/49189062306) | Todos os jobs passaram na versão v1.1.0 |
| Falha | [execução](https://github.com/FernandoRoque91/agendamento-consultas-api/actions/runs/47939723460) | Falha no teste de conflito de horário |
| Correção | [execução](https://github.com/FernandoRoque91/agendamento-consultas-api/actions/runs/49188790002) | Pipeline voltou a passar depois da restauração da validação de conflito |

### Falha provocada

1. **O que foi feito:** na branch `fix/demo-falha-conflito`, removemos de `app/services.py` a verificação de conflito de horário do médico, simulando um bug.
2. **Como a falha foi identificada:**
   - no Pull Request, o job `test` falhou;
   - o log mostrou `test_nao_permite_dois_agendamentos_no_mesmo_horario_do_medico` com `assert 201 == 409`, ou seja, a API aceitou duas consultas no mesmo horário;
   - o build e o deploy não rodaram, e o merge ficou bloqueado.
3. **Como foi corrigida:** a verificação voltou em um novo commit na mesma branch. O pipeline passou e o Pull Request foi aceito.
