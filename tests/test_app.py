import pytest
from app import create_app, db
from app.models import Aluno, Usuario


@pytest.fixture
def app():
    app = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
    })
    with app.app_context():
        admin = Usuario(
            nome="Admin Teste",
            email="admin@teste.com",
            perfil="admin",
            ativo=True,
        )
        admin.definir_senha("senha123")

        instrutor = Usuario(
            nome="Instrutor Teste",
            email="instrutor@teste.com",
            perfil="instrutor",
            ativo=True,
        )
        instrutor.definir_senha("senha123")

        inativo = Usuario(
            nome="Inativo Teste",
            email="inativo@teste.com",
            perfil="instrutor",
            ativo=False,
        )
        inativo.definir_senha("senha123")

        db.session.add_all([admin, instrutor, inativo])
        db.session.commit()

    yield app


@pytest.fixture
def client(app):
    return app.test_client()


def fazer_login(client, email, senha):
    return client.post(
        "/login",
        data={"email": email, "senha": senha},
        follow_redirects=True,
    )


def test_redireciona_anonimo_para_login(client):
    resposta = client.get("/")
    assert resposta.status_code == 302
    assert "/login" in resposta.headers["Location"]


def test_login_invalido_e_conta_desativada(client):
    resp_erro = fazer_login(client, "admin@teste.com", "errada")
    assert b"E-mail ou senha inv" in resp_erro.data

    resp_inativo = fazer_login(client, "inativo@teste.com", "senha123")
    assert b"conta est" in resp_inativo.data


def test_dashboard_carrega_para_admin_logado(client):
    fazer_login(client, "admin@teste.com", "senha123")
    resposta = client.get("/")
    assert resposta.status_code == 200
    assert b"CPM JIU-JITSU" in resposta.data
    assert b"Nova Matr" in resposta.data


def test_permissoes_instrutor_restritas(client, app):
    fazer_login(client, "instrutor@teste.com", "senha123")

    resp_painel = client.get("/")
    assert resp_painel.status_code == 200
    assert b"Nova Matr" not in resp_painel.data

    resp_equipe = client.get("/equipe", follow_redirects=True)
    assert b"Acesso restrito ao administrador" in resp_equipe.data

    client.post(
        "/alunos/novo",
        data={
            "nome_completo": "Aluno Bloqueado",
            "data_nascimento": "2015-05-10",
            "nome_responsavel": "Resp Teste",
            "telefone_contato": "83999990000",
        },
    )
    with app.app_context():
        assert Aluno.query.filter_by(
            nome_completo="Aluno Bloqueado"
        ).first() is None


def test_admin_cadastra_aluno_e_gerencia_equipe(client, app):
    fazer_login(client, "admin@teste.com", "senha123")

    client.post(
        "/alunos/novo",
        data={
            "nome_completo": "Lucas Almeida",
            "data_nascimento": "2014-03-20",
            "nome_responsavel": "Carlos Almeida",
            "telefone_contato": "83988887777",
            "faixa_atual": "Cinza",
            "graus": "1",
            "atestado_medico_apto": "on",
        },
    )
    with app.app_context():
        aluno = Aluno.query.filter_by(nome_completo="Lucas Almeida").first()
        assert aluno is not None
        assert aluno.atestado_medico_apto is True

    resp_equipe = client.post(
        "/equipe",
        data={
            "nome": "Monitor Novo",
            "email": "monitor@teste.com",
            "perfil": "monitor",
            "senha": "cpm2026",
        },
        follow_redirects=True,
    )
    assert b"Monitor Novo" in resp_equipe.data


def test_api_status_operacional(client):
    resposta = client.get("/api/status")
    assert resposta.status_code == 200
    dados = resposta.get_json()
    assert dados["sistema"] == "CPM-JIUJITSU"
    assert dados["status"] == "operacional"
