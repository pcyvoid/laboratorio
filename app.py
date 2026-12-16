import calendar
import os
from datetime import date, datetime, timedelta
from functools import wraps

from flask import Flask, redirect, render_template, request, session, url_for
from markupsafe import Markup, escape

from database import Database
from excecoes import AutenticacaoError, LaboratorioError, ValidacaoError
from repositories import (
    AlunoRepositorio, AtividadeRepositorio, PresencaRepositorio, UsuarioRepositorio, AvisoRepositorio,
)
from services import LaboratorioService

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "troque-esta-chave-em-producao")

# Montagem das dependências: o mesmo Database é compartilhado pelos repositórios,
# e o serviço recebe os repositórios prontos.
db = Database()
servico = LaboratorioService(
    UsuarioRepositorio(db),
    AlunoRepositorio(db),
    PresencaRepositorio(db),
    AtividadeRepositorio(db),
    AvisoRepositorio(db),
)

def requer_papel(papel):
    """Decorator de acesso: exige o papel ('Professor' ou 'Aluno') na sessão.
    Substitui os if repetidos em todas as rotas."""
    def decorador(rota):
        @wraps(rota)
        def protegida(*args, **kwargs):
            if session.get("usuario_papel") != papel:
                return redirect(url_for("index"))
            return rota(*args, **kwargs)
        return protegida
    return decorador

def _ler_data(nome_param, origem):
    valor = (origem.get(nome_param) or "").strip()
    if not valor:
        return None
    for formato in ("%d/%m/%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(valor, formato).date()
        except ValueError:
            pass
    raise ValidacaoError("Data inválida. Use o formato dd/mm/aaaa.")

_MESES = ["Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho",
          "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro"]
_DIAS_SEMANA = ["Dom", "Seg", "Ter", "Qua", "Qui", "Sex", "Sáb"]

_ESTILO_CALENDARIO = """
<style>
.cal { border-collapse: collapse; width: 100%; table-layout: fixed; }
.cal th, .cal td { border: 1px solid #ccc; vertical-align: top; padding: 4px; height: 80px; }
.cal th { height: auto; background: #f3f3f3; }
.cal-vazio { background: #fafafa; }
.cal-hoje { outline: 2px solid #f59e0b; outline-offset: -2px; }
.cal-num { font-size: 12px; color: #555; }
.cal-item { display: block; margin-top: 2px; padding: 1px 4px; border-radius: 4px;
            font-size: 12px; color: #fff; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.cal-bolsista { background: #2563eb; }
.cal-voluntario { background: #16a34a; }
.cal-pendente { opacity: .55; border: 1px dashed #000; }
.cal-aviso { display: block; margin-top: 2px; padding: 1px 4px; border-radius: 4px;
             font-size: 10px; line-height: 1.2; white-space: normal; overflow-wrap: anywhere;
             background: #fef3c7; color: #92400e; border: 1px solid #f59e0b; }
.cal-x { border: 0; background: none; color: #b91c1c; font-weight: bold; cursor: pointer; margin-left: 4px; }
.cal-legenda span { display: inline-block; margin-right: 12px; }
.cal-legenda i { display: inline-block; width: 12px; height: 12px; border-radius: 3px; margin-right: 4px; }
.cal-nav { display: flex; justify-content: space-between; align-items: center; margin: 8px 0; }
</style>
"""

def _html_calendario(eventos, avisos, ano, mes, rota):
    """Monta o calendário do mês: presenças coloridas pelo tipo do aluno e avisos do professor."""
    editavel = rota == "professor"  # só o professor remove avisos

    por_dia = {}
    for ev in eventos:
        por_dia.setdefault(ev["data"], []).append(ev)
    avisos_por_dia = {}
    for av in avisos:
        avisos_por_dia.setdefault(av["data"], []).append(av)

    hoje = date.today().isoformat()
    linhas = [] 
    formularios = ""
    for semana in calendar.Calendar(firstweekday=6).monthdayscalendar(ano, mes):
        celulas = []
        for dia in semana:
            if dia == 0:
                celulas.append("<td class='cal-vazio'></td>")
                continue
            chave = date(ano, mes, dia).isoformat()
            itens = ""
            for av in avisos_por_dia.get(chave, []):
                botao = ""
                if editavel:
                    botao = (
                        f"<button type='submit' form='aviso-{av['id']}' class='cal-x' "
                        "title='Remover aviso' onclick=\"return confirm('Remover este aviso?');\">&times;</button>"
                    )
                    formularios += (
                        f"<form id='aviso-{av['id']}' method='post' "
                        f"action='{url_for('remover_aviso', id_aviso=av['id'])}'></form>"
                    )
                itens += f"<span class='cal-aviso' title='{escape(av['texto'])}'>{escape(av['texto'])}{botao}</span>"
            for ev in por_dia.get(chave, []):
                cor = "#2563eb" if ev["tipo"] == "AlunoBolsista" else "#16a34a"
                classe = "cal-item" + ("" if ev["confirmada"] else " cal-pendente")
                titulo = f"{ev['nome']} - {ev['hora']} ({ev['status']})"
                itens += (
                    f"<span class='{classe}' style='background:{cor};' "
                    f"title='{escape(titulo)}'>{escape(ev['nome'])}</span>"
                )
            destaque = " cal-hoje" if chave == hoje else ""
            celulas.append(f"<td class='{destaque.strip()}'><span class='cal-num'>{dia}</span>{itens}</td>")
        linhas.append("<tr>" + "".join(celulas) + "</tr>")

    anterior = date(ano, mes, 1) - timedelta(days=1)
    proximo = date(ano, mes, 28) + timedelta(days=4)
    link_ant = url_for(rota, mes=f"{anterior.year}-{anterior.month:02d}")
    link_prox = url_for(rota, mes=f"{proximo.year}-{proximo.month:02d}")
    cabecalho = "".join(f"<th>{d}</th>" for d in _DIAS_SEMANA)

    return Markup(
        _ESTILO_CALENDARIO
        + f"<div class='cal-nav'><a href='{link_ant}'>&laquo; Anterior</a>"
          f"<strong>{_MESES[mes - 1]} de {ano}</strong>"
          f"<a href='{link_prox}'>Próximo &raquo;</a></div>"
        + f"<table class='cal'><tr>{cabecalho}</tr>{''.join(linhas)}</table>{formularios}"
        + "<p class='cal-legenda'>"
          "<span><i class='cal-bolsista'></i>Bolsista (16 h)</span>"
          "<span><i class='cal-voluntario'></i>Voluntário (8 h)</span>"
          "<span><i style='background:#fde68a'></i>Aviso</span>"
    )


def _calendario_da_pagina(rota):
    valor = (request.args.get("mes") or "").strip()

    try:
        ano, mes = map(int, valor.split("-"))
        date(ano, mes, 1)

    except ValueError:
        hoje = date.today()
        ano, mes = hoje.year, hoje.month

    return _html_calendario(
        servico.eventos_calendario(),
        servico.avisos_calendario(),
        ano,
        mes,
        rota
    )


@app.errorhandler(LaboratorioError)
def tratar_erro_de_negocio(erro):
    pagina = f"<p>{escape(str(erro))}</p><p><a href='javascript:history.back()'>Voltar</a></p>"
    return pagina, erro.codigo_http

@app.route("/")
def index():
    return render_template("login.html", e=False)

@app.route("/logar", methods=["POST"])
def logar():
    try:
        usuario = servico.autenticar(request.form["id"], request.form["senha"])
    except AutenticacaoError:
        return render_template("login.html", e=True)

    session.clear()
    session["usuario_id"] = usuario.id
    session["usuario_papel"] = usuario.papel()

    return redirect(url_for(usuario.rota_padrao()))

@app.route("/professor")
@requer_papel("Professor")
def professor():
    alunos = servico.listar_alunos_com_presencas()
    return render_template(
        "professor.html",
        bolsistas=[a for a in alunos if a["tipo_codigo"] == "AlunoBolsista"],
        voluntarios=[a for a in alunos if a["tipo_codigo"] == "AlunoVoluntario"],
        calendario=_calendario_da_pagina("professor"),
        atividades=servico.listar_atividades(session["usuario_id"]),
    )

@app.route("/professor/presenca/<int:id_presenca>/confirmar", methods=["POST"])
@requer_papel("Professor")
def confirmar_presenca(id_presenca):
    servico.confirmar_presenca(id_presenca)
    return redirect(url_for("professor"))

@app.route("/professor/aluno/adicionar", methods=["POST"])
@requer_papel("Professor")
def adicionar_aluno():
    servico.cadastrar_aluno(
        request.form["id"],
        request.form["nome"],
        request.form["senha"],
        request.form.get("curso"),
        request.form.get("tipo", "AlunoBolsista"),
    )
    return redirect(url_for("professor"))

@app.route("/professor/aluno/remover/<id_aluno>", methods=["POST"])
@requer_papel("Professor")
def remover_aluno(id_aluno):
    servico.remover_aluno(session["usuario_id"], id_aluno)
    return redirect(url_for("professor"))

@app.route("/professor/presenca/<id_aluno>", methods=["POST"])
@requer_papel("Professor")
def registrar_presenca(id_aluno):
    servico.registrar_presenca(id_aluno)
    return redirect(url_for("professor"))

@app.route("/professor/aviso/adicionar", methods=["POST"])
@requer_papel("Professor")
def adicionar_aviso():
    dia = _ler_data("data", request.form)
    servico.adicionar_aviso(dia, request.form.get("texto"))
    return redirect(url_for("professor", mes=dia.strftime("%Y-%m")))

@app.route("/professor/aviso/<int:id_aviso>/remover", methods=["POST"])
@requer_papel("Professor")
def remover_aviso(id_aviso):
    servico.remover_aviso(id_aviso)
    return redirect(url_for("professor"))

@app.route("/professor/atividade/adicionar", methods=["POST"])
@requer_papel("Professor")
def adicionar_atividade_professor():
    servico.adicionar_atividade(session["usuario_id"], request.form["descricao"])
    return redirect(url_for("professor"))


@app.route("/professor/atividade/<int:id_atividade>/concluir", methods=["POST"])
@requer_papel("Professor")
def concluir_atividade_professor(id_atividade):
    servico.alternar_atividade(id_atividade)
    return redirect(url_for("professor"))

@app.route("/professor/atividade/<int:id_atividade>/remover", methods=["POST"])
@requer_papel("Professor")
def remover_atividade_professor(id_atividade):
    servico.remover_atividade(id_atividade)
    return redirect(url_for("professor"))

@app.route("/aluno")
@requer_papel("Aluno")
def aluno():
    presencas, atividades = servico.painel_aluno(session["usuario_id"])
    return render_template(
        "aluno.html",
        presencas=presencas,
        atividades=atividades,
        calendario=_calendario_da_pagina("aluno"),
    )

@app.route("/aluno/presenca/solicitar", methods=["POST"])
@requer_papel("Aluno")
def solicitar_presenca():
    dia = _ler_data("data", request.form)
    servico.solicitar_presenca(session["usuario_id"], dia, request.form.get("hora"))
    return redirect(url_for("aluno"))

@app.route("/aluno/atividade/adicionar", methods=["POST"])
@requer_papel("Aluno")
def adicionar_atividade():
    servico.adicionar_atividade(session["usuario_id"], request.form["descricao"])
    return redirect(url_for("aluno"))

@app.route("/aluno/atividade/<int:id_atividade>/concluir", methods=["POST"])
@requer_papel("Aluno")
def concluir_atividade(id_atividade):
    servico.alternar_atividade(id_atividade)
    return redirect(url_for("aluno"))

@app.route("/aluno/atividade/<int:id_atividade>/remover", methods=["POST"])
@requer_papel("Aluno")
def remover_atividade(id_atividade):
    servico.remover_atividade(id_atividade, session["usuario_id"])
    return redirect(url_for("aluno"))

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))

if __name__ == "__main__":
    app.run(debug=True)
