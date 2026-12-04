from flask import Blueprint, jsonify, render_template
from app.models import Aluno

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def index():
    total_alunos = Aluno.query.filter_by(ativo=True).count()
    atestados_pendentes = Aluno.query.filter_by(
        ativo=True, atestado_medico_apto=False
    ).count()
    autorizacoes_pendentes = Aluno.query.filter_by(
        ativo=True, autorizacao_pais=False
    ).count()

    return render_template(
        "dashboard.html",
        total_alunos=total_alunos,
        atestados_pendentes=atestados_pendentes,
        autorizacoes_pendentes=autorizacoes_pendentes
    )


@main_bp.route("/api/status")
def api_status():
    return jsonify({
        "fase": 1,
        "sistema": "CPM-JIUJITSU",
        "status": "operacional"
    })
