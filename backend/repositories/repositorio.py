from banco import bd
from models import Usuario, Atividade, Inscricao


def salvar(objeto):
    bd.session.add(objeto)
    bd.session.commit()
    return objeto


def excluir(objeto):
    bd.session.delete(objeto)
    bd.session.commit()


def usuario_por_email(email):
    return Usuario.query.filter_by(email=email).first()


def buscar_usuario(id):
    return bd.session.get(Usuario, id)


def listar_atividades():
    return Atividade.query.order_by(Atividade.inicio).all()


def buscar_atividade(id):
    return bd.session.get(Atividade, id)


def buscar_inscricao(usuario_id, atividade_id):
    return Inscricao.query.filter_by(usuario_id=usuario_id, atividade_id=atividade_id).first()


def inscricoes_do_usuario(usuario_id):
    return Inscricao.query.filter_by(usuario_id=usuario_id).all()


def inscritos_na_atividade(atividade_id):
    return Inscricao.query.filter_by(atividade_id=atividade_id).all()


def listar_inscricoes():
    return Inscricao.query.order_by(Inscricao.id).all()
