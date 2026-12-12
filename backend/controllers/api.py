from flask import Blueprint, request, jsonify, session, abort, send_file
from services import servico
from repositories import repositorio as repo

api = Blueprint('api', __name__, url_prefix='/api')


def dados_json():
    dados = request.get_json()
    if not isinstance(dados, dict):
        abort(400, 'Envie um objeto JSON.')
    return dados


def usuario_atual(tipo=None):
    usuario = repo.buscar_usuario(session.get('usuario_id')) if session.get('usuario_id') else None
    if not usuario:
        abort(401, 'Faça login primeiro.')
    if tipo and usuario.tipo != tipo:
        abort(403, 'Você não tem permissão.')
    return usuario


@api.post('/cadastro')
def cadastro():
    usuario = servico.cadastrar(dados_json())
    return jsonify(usuario.dados()), 201


@api.post('/login')
def login():
    usuario = servico.autenticar(dados_json())
    session.clear()
    session['usuario_id'] = usuario.id
    return jsonify(usuario.dados())


@api.get('/usuario')
def usuario():
    return jsonify(usuario_atual().dados())


@api.post('/logout')
def logout():
    session.clear()
    return jsonify(mensagem='Sessão encerrada.')


@api.get('/atividades')
def listar():
    usuario = usuario_atual()
    atividades = repo.listar_atividades()
    return jsonify([atividade.dados(usuario.tipo == 'admin') for atividade in atividades])


@api.post('/atividades')
def criar():
    usuario_atual('admin')
    atividade = servico.salvar_atividade(dados_json())
    return jsonify(atividade.dados()), 201


@api.put('/atividades/<int:id>')
def editar(id):
    usuario_atual('admin')
    atividade = servico.salvar_atividade(dados_json(), id)
    return jsonify(atividade.dados())


@api.delete('/atividades/<int:id>')
def excluir(id):
    usuario_atual('admin')
    servico.excluir_atividade(id)
    return jsonify(mensagem='Atividade excluída.')


@api.post('/inscricoes/<int:id>')
def inscrever(id):
    usuario = usuario_atual('estudante')
    servico.inscrever(usuario.id, id)
    return jsonify(mensagem='Inscrição realizada.'), 201


@api.delete('/inscricoes/<int:id>')
def cancelar(id):
    usuario = usuario_atual('estudante')
    servico.cancelar(usuario.id, id)
    return jsonify(mensagem='Inscrição cancelada.')


@api.get('/minhas-inscricoes')
def minhas_inscricoes():
    usuario = usuario_atual('estudante')
    inscricoes = repo.inscricoes_do_usuario(usuario.id)
    return jsonify([{'atividade_id': i.atividade_id, 'presente': i.presente} for i in inscricoes])


@api.get('/atividades/<int:id>/inscritos')
def inscritos(id):
    usuario_atual('admin')
    servico.buscar_atividade(id)
    inscricoes = repo.inscritos_na_atividade(id)
    return jsonify([{'nome': i.usuario.nome, 'email': i.usuario.email, 'presente': i.presente} for i in inscricoes])


@api.get('/inscritos')
def todos_inscritos():
    usuario_atual('admin')
    inscricoes = repo.listar_inscricoes()
    return jsonify([{
        'id': i.id,
        'nome': i.usuario.nome,
        'email': i.usuario.email,
        'atividade': i.atividade.titulo,
        'presente': i.presente
    } for i in inscricoes])


@api.post('/atividades/<int:id>/token')
def token(id):
    usuario_atual('admin')
    atividade = servico.gerar_token(id)
    return jsonify(token=atividade.token)


@api.post('/atividades/<int:id>/presenca')
def presenca(id):
    usuario = usuario_atual('estudante')
    servico.confirmar_presenca(usuario.id, id, dados_json().get('token'))
    return jsonify(mensagem='Presença confirmada.')


@api.post('/atividades/<int:id>/concluir')
def concluir(id):
    usuario_atual('admin')
    servico.concluir_atividade(id)
    return jsonify(mensagem='Atividade concluída.')


@api.get('/certificados/<int:id>')
def certificado(id):
    usuario = usuario_atual('estudante')
    arquivo = servico.gerar_certificado(usuario.id, id)
    return send_file(arquivo, mimetype='application/pdf', as_attachment=True,
                     download_name=f'certificado-{id}.pdf')
