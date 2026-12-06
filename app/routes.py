from datetime import datetime
from flask import (
    Blueprint, jsonify, redirect, render_template, request, url_for
)
from app import db
from app.models import Aluno

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def index():
    alunos = Aluno.query.filter_by(ativo=True).order_by(
        Aluno.nome_completo
    ).all()
    total_alunos = len(alunos)
    atestados_pendentes = Aluno.query.filter_by(
        ativo=True, atestado_medico_apto=False
    ).count()
    autorizacoes_pendentes = Aluno.query.filter_by(
        ativo=True, autorizacao_pais=False
    ).count()

    return render_template(
        "dashboard.html",
        alunos=alunos,
        total_alunos=total_alunos,
        atestados_pendentes=atestados_pendentes,
        autorizacoes_pendentes=autorizacoes_pendentes,
    )


@main_bp.route("/alunos/novo", methods=["POST"])
def cadastrar_aluno():
    nome_completo = request.form.get("nome_completo", "").strip()
    data_nasc_str = request.form.get("data_nascimento", "")
    nome_responsavel = request.form.get("nome_responsavel", "").strip()
    telefone_contato = request.form.get("telefone_contato", "").strip()
    faixa_atual = request.form.get("faixa_atual", "Branca")
    graus = int(request.form.get("graus", 0))
    observacoes_saude = request.form.get("observacoes_saude", "").strip()

    autorizacao_pais = request.form.get("autorizacao_pais") == "on"
    atestado_medico_apto = request.form.get("atestado_medico_apto") == "on"

    if nome_completo and data_nasc_str and nome_responsavel:
        data_nascimento = datetime.strptime(
            data_nasc_str, "%Y-%m-%d"
        ).date()
        novo_aluno = Aluno(
            nome_completo=nome_completo,
            data_nascimento=data_nascimento,
            nome_responsavel=nome_responsavel,
            telefone_contato=telefone_contato,
            faixa_atual=faixa_atual,
            graus=graus,
            autorizacao_pais=autorizacao_pais,
            atestado_medico_apto=atestado_medico_apto,
            observacoes_saude=observacoes_saude or None,
        )
        db.session.add(novo_aluno)
        db.session.commit()

    return redirect(url_for("main.index"))


@main_bp.route(
    "/alunos/<int:aluno_id>/status/<string:tipo>", methods=["POST"]
)
def alternar_status(aluno_id, tipo):
    aluno = db.get_or_404(Aluno, aluno_id)

    if tipo == "atestado":
        aluno.atestado_medico_apto = not aluno.atestado_medico_apto
    elif tipo == "autorizacao":
        aluno.autorizacao_pais = not aluno.autorizacao_pais
    elif tipo == "ativo":
        aluno.ativo = not aluno.ativo

    db.session.commit()
    return redirect(url_for("main.index"))


@main_bp.route("/alunos/<int:aluno_id>/editar", methods=["POST"])
def editar_aluno(aluno_id):
    aluno = db.get_or_404(Aluno, aluno_id)

    nome_completo = request.form.get("nome_completo", "").strip()
    data_nasc_str = request.form.get("data_nascimento", "")
    nome_responsavel = request.form.get("nome_responsavel", "").strip()
    telefone_contato = request.form.get("telefone_contato", "").strip()

    if nome_completo and data_nasc_str and nome_responsavel:
        aluno.nome_completo = nome_completo
        aluno.data_nascimento = datetime.strptime(
            data_nasc_str, "%Y-%m-%d"
        ).date()
        aluno.nome_responsavel = nome_responsavel
        aluno.telefone_contato = telefone_contato
        aluno.faixa_atual = request.form.get("faixa_atual", "Branca")
        aluno.graus = int(request.form.get("graus", 0))
        obs = request.form.get("observacoes_saude", "").strip()
        aluno.observacoes_saude = obs or None
        db.session.commit()

    return redirect(url_for("main.index"))


@main_bp.route("/api/status")
def api_status():
    return jsonify({
        "fase": 2,
        "sistema": "CPM-JIUJITSU",
        "status": "operacional"
    })
