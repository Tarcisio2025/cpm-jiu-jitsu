from datetime import datetime, date, timezone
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
    aulas_desde_ultima_graduacao = db.Column(db.Integer, nullable=False, default=0)
    meta_aulas_graduacao = db.Column(db.Integer, nullable=False, default=25)
    autorizacao_pais = db.Column(db.Boolean, nullable=False, default=False)
    atestado_medico_apto = db.Column(db.Boolean, nullable=False, default=False)
    observacoes_saude = db.Column(db.Text, nullable=True)
    ativo = db.Column(db.Boolean, nullable=False, default=True)
    data_matricula = db.Column(
        db.DateTime, default=lambda: datetime.now(timezone.utc)
    )

    presencas = db.relationship(
        "Presenca", backref="aluno", lazy=True, cascade="all, delete-orphan"
    )

    @property
    def idade_ano_cbjj(self):
        """Calcula a idade conforme critério CBJJ (ano atual - ano de nascimento)."""
        return date.today().year - self.data_nascimento.year

    @property
    def apto_proximo_grau(self):
        return self.aulas_desde_ultima_graduacao >= self.meta_aulas_graduacao

    @property
    def apto_faixa_azul_16(self):
        """Avisa quando o aluno está no ano dos 16 anos e ainda usa faixa infantojuvenil."""
        faixas_infantojuvenis = (
            "Cinza", "Amarela", "Laranja", "Verde"
        )
        eh_infantojuvenil = any(
            self.faixa_atual.startswith(cor) for cor in faixas_infantojuvenis
        )
        return self.idade_ano_cbjj >= 16 and eh_infantojuvenil

    @property
    def status_graduacao_alerta(self):
        """Retorna texto informativo para o painel sem bloquear a decisão do professor."""
        if self.apto_faixa_azul_16:
            return f"{self.idade_ano_cbjj} anos • Apto à Transição Faixa Azul (CBJJ)"
        if self.apto_proximo_grau:
            if self.graus >= 4:
                return f"{self.aulas_desde_ultima_graduacao}/{self.meta_aulas_graduacao} aulas • Meta atingida (Avaliar Troca de Faixa)"
            return f"{self.aulas_desde_ultima_graduacao}/{self.meta_aulas_graduacao} aulas • Meta atingida (Próximo Grau)"
        return None


class Presenca(db.Model):
    __tablename__ = "presencas"

    id = db.Column(db.Integer, primary_key=True)
    aluno_id = db.Column(db.Integer, db.ForeignKey("alunos.id"), nullable=False)
    data_aula = db.Column(db.Date, nullable=False, default=date.today)
    presente = db.Column(db.Boolean, nullable=False, default=True)
    registrado_por_id = db.Column(
        db.Integer, db.ForeignKey("usuarios.id"), nullable=True
    )
    criado_em = db.Column(
        db.DateTime, default=lambda: datetime.now(timezone.utc)
    )

    __table_args__ = (
        db.UniqueConstraint("aluno_id", "data_aula", name="uq_aluno_data_aula"),
    )