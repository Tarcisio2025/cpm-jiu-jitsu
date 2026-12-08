from datetime import datetime, timezone
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from app import db


class Usuario(UserMixin, db.Model):
    __tablename__ = "usuarios"

    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    senha_hash = db.Column(db.String(256), nullable=False)
    perfil = db.Column(
        db.String(20), nullable=False, default="instrutor"
    )  # admin, instrutor, monitor
    ativo = db.Column(db.Boolean, default=True, nullable=False)
    criado_em = db.Column(
        db.DateTime, default=lambda: datetime.now(timezone.utc)
    )

    @property
    def is_active(self):
        return self.ativo

    @property
    def is_admin(self):
        return self.perfil == "admin"

    def definir_senha(self, senha_plana):
        self.senha_hash = generate_password_hash(senha_plana)

    def verificar_senha(self, senha_plana):
        return check_password_hash(self.senha_hash, senha_plana)


class Aluno(db.Model):
    __tablename__ = "alunos"

    id = db.Column(db.Integer, primary_key=True)
    usuario_id = db.Column(
        db.Integer, db.ForeignKey("usuarios.id"), nullable=True
    )
    nome_completo = db.Column(db.String(150), nullable=False)
    data_nascimento = db.Column(db.Date, nullable=False)
    nome_responsavel = db.Column(db.String(150), nullable=False)
    telefone_contato = db.Column(db.String(30), nullable=False)
    faixa_atual = db.Column(db.String(30), nullable=False, default="Branca")
    graus = db.Column(db.Integer, nullable=False, default=0)
    autorizacao_pais = db.Column(db.Boolean, nullable=False, default=False)
    atestado_medico_apto = db.Column(db.Boolean, nullable=False, default=False)
    observacoes_saude = db.Column(db.Text, nullable=True)
    ativo = db.Column(db.Boolean, nullable=False, default=True)
    data_matricula = db.Column(
        db.DateTime, default=lambda: datetime.now(timezone.utc)
    )
