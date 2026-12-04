import pytest
from app import create_app


@pytest.fixture
def client():
    app = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"
    })
    with app.test_client() as client:
        yield client


def test_dashboard_html_carrega(client):
    resposta = client.get("/")
    assert resposta.status_code == 200
    assert b"CPM JIU-JITSU" in resposta.data


def test_api_status_operacional(client):
    resposta = client.get("/api/status")
    assert resposta.status_code == 200
    dados = resposta.get_json()
    assert dados["sistema"] == "CPM-JIUJITSU"
    assert dados["status"] == "operacional"
