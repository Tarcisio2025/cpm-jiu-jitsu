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


def test_rota_inicial_operacional(client):
    resposta = client.get("/")
    assert resposta.status_code == 200
    dados = resposta.get_json()
    assert dados["sistema"] == "CPM-JIUJITSU"
    assert dados["status"] == "operacional"
