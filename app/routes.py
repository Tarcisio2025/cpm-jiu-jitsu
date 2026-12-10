from datetime import datetime, date
from flask import (
    Blueprint,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    url_for,
)
from flask_login import current_user, login_required, login_user, logout_user
from app import db
from app.models import Aluno, Presenca, Usuario

main_bp = Blueprint("main", __name__)


@main_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.index"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        senha = request.form.get("senha", "")

        usuario = Usuario.query.filter_by(email=email).first()

        if usuario and usuario.verificar_senha(senha):
            if not usuario.ativo:
                flash(
                    "Esta conta está desativada. Contate o administrador.",
                    "danger",
                )
                return redirect(url_for("main.login"))

            login_user(usuario)
            return redirect(url_for("main.index"))

        flash("E-mail ou senha inválidos.", "danger")

    return render_template("login.html")


@main_bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash("Sessão encerrada com segurança.", "info")
    return redirect(url_for("main.login"))


@main_bp.route("/")
@login_required
def index():
    alunos = (
        Aluno.query.filter_by(ativo=True)
        .order_by(Aluno.nome_completo)
        .all()
    )
    total_alunos = len(alunos)
    atestados_pendentes = Aluno.query.filter_by(
        ativo=True, atestado_medico_apto=False
    ).count()
    autorizacoes_pendentes = Aluno.query.filter_by(
        ativo=True, autorizacao_pais=False
    ).count()

    data_selecionada_str = request.args.get("data_aula")
    if data_selecionada_str:
        try:
            data_aula = datetime.strptime(data_selecionada_str, "%Y-%m-%d").date()
        except ValueError:
            data_aula = date.today()
    else:
        data_aula = date.today()

    presencas_do_dia = Presenca.query.filter_by(data_aula=data_aula).all()
    mapa_presencas = {p.aluno_id: p.presente for p in presencas_do_dia}

    return render_template(
        "dashboard.html",
        alunos=alunos,
        total_alunos=total_alunos,
        atestados_pendentes=atestados_pendentes,
        autorizacoes_pendentes=autorizacoes_pendentes,
        data_aula=data_aula.strftime("%Y-%m-%d"),
        mapa_presencas=mapa_presencas,
        chamada_ja_realizada=len(presencas_do_dia) > 0,
    )


@main_bp.route("/chamada", methods=["POST"])
@login_required
def salvar_chamada():
    data_aula_str = request.form.get("data_aula", "")
    try:
        data_aula = datetime.strptime(data_aula_str, "%Y-%m-%d").date()
    except ValueError:
        data_aula = date.today()

    presentes_ids = {
        int(aid) for aid in request.form.getlist("presentes") if aid.isdigit()
    }

    alunos_ativos = Aluno.query.filter_by(ativo=True).all()
    total_presentes = 0

    for aluno in alunos_ativos:
        esta_presente = aluno.id in presentes_ids
        if esta_presente:
            total_presentes += 1

        registro = Presenca.query.filter_by(
            aluno_id=aluno.id, data_aula=data_aula
        ).first()

        if registro is None:
            novo_registro = Presenca(
                aluno_id=aluno.id,
                data_aula=data_aula,
                presente=esta_presente,
                registrado_por_id=current_user.id,
            )
            db.session.add(novo_registro)
            if esta_presente:
                aluno.aulas_desde_ultima_graduacao += 1
        else:
            if not registro.presente and esta_presente:
                aluno.aulas_desde_ultima_graduacao += 1
            elif registro.presente and not esta_presente:
                aluno.aulas_desde_ultima_graduacao = max(
                    0, aluno.aulas_desde_ultima_graduacao - 1
                )
            registro.presente = esta_presente
            registro.registrado_por_id = current_user.id

    db.session.commit()
    flash(
        f"Chamada do dia {data_aula.strftime('%d/%m/%Y')} salva! ({total_presentes} presente(s))",
        "success",
    )
    return redirect(url_for("main.index", data_aula=data_aula.strftime("%Y-%m-%d")))


@main_bp.route("/alunos/<int:aluno_id>/graduar", methods=["POST"])
@login_required
def graduar_aluno(aluno_id):
    aluno = db.get_or_404(Aluno, aluno_id)

    nova_faixa = request.form.get("nova_faixa", aluno.faixa_atual).strip()
    novos_graus = int(request.form.get("novos_graus", aluno.graus))
    nova_meta = int(request.form.get("meta_aulas", aluno.meta_aulas_graduacao))

    aluno.faixa_atual = nova_faixa
    aluno.graus = novos_graus
    aluno.meta_aulas_graduacao = max(1, nova_meta)
    aluno.aulas_desde_ultima_graduacao = 0

    db.session.commit()
    flash(
        f"Graduação de {aluno.nome_completo} atualizada para {nova_faixa} ({novos_graus}º grau) e contador reiniciado!",
        "success",
    )
    return redirect(url_for("main.index"))


@main_bp.route("/alunos/novo", methods=["POST"])
@login_required
def cadastrar_aluno():
    if not current_user.is_admin:
        flash("Apenas o administrador pode cadastrar novos alunos.", "danger")
        return redirect(url_for("main.index"))

    nome_completo = request.form.get("nome_completo", "").strip()
    data_nasc_str = request.form.get("data_nascimento", "")
    nome_responsavel = request.form.get("nome_responsavel", "").strip()
    telefone_contato = request.form.get("telefone_contato", "").strip()
    faixa_atual = request.form.get("faixa_atual", "Branca")
    graus = int(request.form.get("graus", 0))
    meta_aulas = int(request.form.get("meta_aulas_graduacao", 25))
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
            meta_aulas_graduacao=max(1, meta_aulas),
            autorizacao_pais=autorizacao_pais,
            atestado_medico_apto=atestado_medico_apto,
            observacoes_saude=observacoes_saude or None,
        )
        db.session.add(novo_aluno)
        db.session.commit()
        flash("Aluno cadastrado com sucesso!", "success")

    return redirect(url_for("main.index"))


@main_bp.route(
    "/alunos/<int:aluno_id>/status/<string:tipo>", methods=["POST"]
)
@login_required
def alternar_status(aluno_id, tipo):
    aluno = db.get_or_404(Aluno, aluno_id)

    if tipo == "ativo" and not current_user.is_admin:
        flash(
            "Apenas o administrador pode desativar o cadastro de um aluno.",
            "danger",
        )
        return redirect(url_for("main.index"))

    if tipo == "atestado":
        aluno.atestado_medico_apto = not aluno.atestado_medico_apto
    elif tipo == "autorizacao":
        aluno.autorizacao_pais = not aluno.autorizacao_pais
    elif tipo == "ativo":
        aluno.ativo = not aluno.ativo

    db.session.commit()
    return redirect(url_for("main.index"))


@main_bp.route("/alunos/<int:aluno_id>/editar", methods=["POST"])
@login_required
def editar_aluno(aluno_id):
    if not current_user.is_admin:
        flash(
            "Apenas o administrador pode editar os dados cadastrais.",
            "danger",
        )
        return redirect(url_for("main.index"))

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
        aluno.meta_aulas_graduacao = max(
            1, int(request.form.get("meta_aulas_graduacao", aluno.meta_aulas_graduacao))
        )
        obs = request.form.get("observacoes_saude", "").strip()
        aluno.observacoes_saude = obs or None
        db.session.commit()
        flash("Dados do aluno atualizados!", "success")

    return redirect(url_for("main.index"))


@main_bp.route("/equipe", methods=["GET", "POST"])
@login_required
def gerenciar_equipe():
    if not current_user.is_admin:
        flash("Acesso restrito ao administrador.", "danger")
        return redirect(url_for("main.index"))

    if request.method == "POST":
        nome = request.form.get("nome", "").strip()
        email = request.form.get("email", "").strip().lower()
        senha = request.form.get("senha", "")
        perfil = request.form.get("perfil", "instrutor")

        if perfil not in ("admin", "instrutor", "monitor"):
            perfil = "instrutor"

        if nome and email and senha:
            existente = Usuario.query.filter_by(email=email).first()
            if existente:
                flash("Já existe um usuário com este e-mail.", "warning")
            else:
                novo_usuario = Usuario(
                    nome=nome,
                    email=email,
                    perfil=perfil,
                    ativo=True,
                )
                novo_usuario.definir_senha(senha)
                db.session.add(novo_usuario)
                db.session.commit()
                flash(
                    f"Acesso criado para {nome} ({perfil})!", "success"
                )
        return redirect(url_for("main.gerenciar_equipe"))

    usuarios = Usuario.query.order_by(Usuario.nome).all()
    return render_template("equipe.html", usuarios=usuarios)


@main_bp.route("/equipe/<int:usuario_id>/alternar", methods=["POST"])
@login_required
def alternar_usuario(usuario_id):
    if not current_user.is_admin:
        flash("Acesso restrito ao administrador.", "danger")
        return redirect(url_for("main.index"))

    usuario = db.get_or_404(Usuario, usuario_id)
    if usuario.id == current_user.id:
        flash("Você não pode desativar sua própria conta.", "warning")
    else:
        usuario.ativo = not usuario.ativo
        db.session.commit()
        status_txt = "ativada" if usuario.ativo else "desativada"
        flash(f"Conta de {usuario.nome} {status_txt}.", "info")

    return redirect(url_for("main.gerenciar_equipe"))


@main_bp.route("/alterar-senha", methods=["POST"])
@login_required
def alterar_senha():
    senha_atual = request.form.get("senha_atual", "")
    nova_senha = request.form.get("nova_senha", "")

    if not current_user.verificar_senha(senha_atual):
        flash("Senha atual incorreta.", "danger")
    elif len(nova_senha) < 6:
        flash("A nova senha deve ter pelo menos 6 caracteres.", "warning")
    else:
        current_user.definir_senha(nova_senha)
        db.session.commit()
        flash("Sua senha foi atualizada com sucesso!", "success")

    return redirect(url_for("main.index"))


@main_bp.route("/api/status")
def api_status():
    return jsonify({
        "fase": 2,
        "sistema": "CPM-JIUJITSU",
        "status": "operacional",
    })