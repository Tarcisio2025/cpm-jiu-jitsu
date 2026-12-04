from datetime import date
from app import create_app, db
from app.models import Usuario, Aluno


def test_criacao_usuario_e_senha_hash():
    app = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"
    })
    with app.app_context():
        instrutor = Usuario(
            nome="Tarcísio Moura",
            email="tarcisio@cpmjiujitsu.org",
            perfil="instrutor"
        )
        instrutor.definir_senha("tatame2026")
        db.session.add(instrutor)
        db.session.commit()

        salvo = Usuario.query.filter_by(
            email="tarcisio@cpmjiujitsu.org"
        ).first()
        assert salvo is not None
        assert salvo.senha_hash != "tatame2026"
        assert salvo.verificar_senha("tatame2026") is True
        assert salvo.verificar_senha("senha_errada") is False


def test_cadastro_aluno_sem_fins_lucrativos():
    app = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"
    })
    with app.app_context():
        aluno = Aluno(
            nome_completo="João Pedro Silva",
            data_nascimento=date(2012, 5, 14),
            nome_responsavel="Maria Silva",
            telefone_contato="(83) 99999-0000",
            autorizacao_pais=True,
            atestado_medico_apto=True
        )
        db.session.add(aluno)
        db.session.commit()

        aluno_salvo = Aluno.query.first()
        assert aluno_salvo is not None
        assert aluno_salvo.faixa_atual == "Branca"
        assert aluno_salvo.autorizacao_pais is True
        assert aluno_salvo.atestado_medico_apto is True
