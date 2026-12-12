from datetime import datetime, timedelta
from secrets import randbelow
from io import BytesIO
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.utils import simpleSplit
import base64
from flask import abort
from werkzeug.security import generate_password_hash, check_password_hash
from models import Usuario, Atividade, Inscricao
from repositories import repositorio as repo


def texto(dados, campo):
    valor = dados.get(campo, '')
    if not isinstance(valor, str):
        abort(400, 'Campo inválido: ' + campo)
    return valor.strip()


def cadastrar(dados, tipo='estudante'):
    nome = texto(dados, 'nome')
    email = texto(dados, 'email').lower()
    senha = dados.get('senha', '')
    if not nome or len(nome) > 120 or '@' not in email or len(email) > 160 or not isinstance(senha, str) or not 8 <= len(senha) <= 128:
        abort(400, 'Informe nome, e-mail e senha de pelo menos 8 caracteres.')
    if repo.usuario_por_email(email):
        abort(409, 'E-mail já cadastrado.')
    usuario = Usuario(nome=nome, email=email, senha_hash=generate_password_hash(senha), tipo=tipo)
    return repo.salvar(usuario)


def autenticar(dados):
    usuario = repo.usuario_por_email(texto(dados, 'email').lower())
    senha = dados.get('senha', '')
    if not usuario or not isinstance(senha, str) or not check_password_hash(usuario.senha_hash, senha):
        abort(401, 'E-mail ou senha incorretos.')
    return usuario


def buscar_atividade(id):
    atividade = repo.buscar_atividade(id)
    if not atividade:
        abort(404, 'Atividade não encontrada.')
    return atividade


def validar_banner(banner):
    if not banner:
        return None
    if not isinstance(banner, str) or len(banner) > 2800000:
        abort(400, 'Banner inválido ou maior que 2 MB.')
    try:
        tipo, conteudo = banner.split(',', 1)
        imagem = base64.b64decode(conteudo, validate=True)
    except ValueError:
        abort(400, 'Imagem inválida.')
    if len(imagem) > 2 * 1024 * 1024:
        abort(400, 'O banner deve ter até 2 MB.')
    if tipo == 'data:image/png;base64' and imagem.startswith(b'\x89PNG\r\n\x1a\n'):
        return banner
    if tipo == 'data:image/jpeg;base64' and imagem.startswith(b'\xff\xd8\xff'):
        return banner
    if tipo == 'data:image/webp;base64' and imagem.startswith(b'RIFF') and imagem[8:12] == b'WEBP':
        return banner
    abort(400, 'Use uma imagem PNG, JPG ou WebP.')


def salvar_atividade(dados, id=None):
    if id is None:
        atividade = Atividade()
    else:
        atividade = buscar_atividade(id)
        if atividade.concluida:
            abort(409, 'Atividade concluída não pode ser editada.')

    titulo = texto(dados, 'titulo')
    local = texto(dados, 'local')
    categoria = dados.get('categoria')
    if not titulo or len(titulo) > 150 or not local or len(local) > 120:
        abort(400, 'Preencha título e local corretamente.')
    if categoria not in ['Palestra', 'Minicurso', 'Jogos']:
        abort(400, 'Categoria inválida.')
    try:
        inicio = datetime.fromisoformat(dados['inicio'])
        vagas = int(dados['vagas'])
        horas = int(dados['carga_horaria'])
    except (KeyError, ValueError, TypeError):
        abort(400, 'Informe data, vagas e carga horária válidas.')
    if not 1 <= vagas <= 10000 or not 1 <= horas <= 10000:
        abort(400, 'Vagas e carga horária devem ser positivas.')
    if id is not None and vagas < len(atividade.inscricoes):
        abort(409, 'O limite não pode ser menor que o número de inscritos.')

    if 'banner' in dados:
        atividade.banner = validar_banner(dados['banner'])

    atividade.titulo = titulo
    atividade.local = local
    atividade.categoria = categoria
    atividade.descricao = texto(dados, 'descricao')
    atividade.inicio = inicio
    atividade.vagas = vagas
    atividade.carga_horaria = horas
    return repo.salvar(atividade)


def excluir_atividade(id):
    atividade = buscar_atividade(id)
    if atividade.inscricoes:
        abort(409, 'Não é possível excluir uma atividade com inscritos.')
    repo.excluir(atividade)


def inscrever(usuario_id, atividade_id):
    atividade = buscar_atividade(atividade_id)
    if atividade.concluida:
        abort(409, 'Atividade concluída.')
    if repo.buscar_inscricao(usuario_id, atividade_id):
        abort(409, 'Você já está inscrito.')
    if len(atividade.inscricoes) >= atividade.vagas:
        abort(409, 'Não há vagas disponíveis.')
    inscricao = Inscricao(usuario_id=usuario_id, atividade_id=atividade_id)
    return repo.salvar(inscricao)


def cancelar(usuario_id, atividade_id):
    inscricao = repo.buscar_inscricao(usuario_id, atividade_id)
    if not inscricao:
        abort(404, 'Inscrição não encontrada.')
    if inscricao.presente or inscricao.atividade.concluida:
        abort(409, 'Não é possível cancelar após a presença ou conclusão.')
    repo.excluir(inscricao)


def gerar_token(atividade_id):
    atividade = buscar_atividade(atividade_id)
    if atividade.concluida:
        abort(409, 'Atividade concluída.')
    atividade.token = str(randbelow(900000) + 100000)
    atividade.token_validade = datetime.now() + timedelta(minutes=15)
    return repo.salvar(atividade)


def confirmar_presenca(usuario_id, atividade_id, token):
    atividade = buscar_atividade(atividade_id)
    inscricao = repo.buscar_inscricao(usuario_id, atividade_id)
    if not inscricao:
        abort(403, 'Você precisa estar inscrito.')
    if inscricao.presente:
        return inscricao
    if atividade.concluida or not atividade.token_validade or datetime.now() >= atividade.token_validade:
        abort(400, 'Código indisponível ou expirado.')
    if not atividade.token or token != atividade.token:
        abort(400, 'Código incorreto.')
    inscricao.presente = True
    return repo.salvar(inscricao)


def concluir_atividade(atividade_id):
    atividade = buscar_atividade(atividade_id)
    atividade.concluida = True
    atividade.token = None
    atividade.token_validade = None
    return repo.salvar(atividade)


def gerar_certificado(usuario_id, atividade_id):
    inscricao = repo.buscar_inscricao(usuario_id, atividade_id)
    if not inscricao or not inscricao.presente or not inscricao.atividade.concluida:
        abort(403, 'Certificado ainda não liberado.')
    atividade = inscricao.atividade
    arquivo = BytesIO()
    pdf = canvas.Canvas(arquivo, pagesize=landscape(A4))
    largura, altura = landscape(A4)
    pdf.setTitle('Certificado de participação - AcademicHub')
    pdf.setStrokeColor('#087C85')
    pdf.setLineWidth(3)
    pdf.rect(30, 30, largura - 60, altura - 60)
    pdf.setFillColor('#102638')
    pdf.setFont('Helvetica-Bold', 17)
    pdf.drawCentredString(largura / 2, 505, 'AcademicHub | Semana Acadêmica')
    pdf.setFont('Helvetica-Bold', 34)
    pdf.drawCentredString(largura / 2, 435, 'CERTIFICADO DE PARTICIPAÇÃO')
    pdf.setFont('Helvetica', 16)
    pdf.drawCentredString(largura / 2, 375, 'Certificamos que')
    pdf.setFont('Helvetica-Bold', 23)
    y = 330
    for linha in simpleSplit(inscricao.usuario.nome, 'Helvetica-Bold', 23, largura - 130):
        pdf.drawCentredString(largura / 2, y, linha)
        y -= 29
    pdf.setFont('Helvetica', 16)
    y -= 12
    texto = f'participou da atividade {atividade.titulo}, realizada em {atividade.inicio:%d/%m/%Y}, com carga horária de {atividade.carga_horaria} hora(s).'
    for linha in simpleSplit(texto, 'Helvetica', 16, largura - 130):
        pdf.drawCentredString(largura / 2, y, linha)
        y -= 22
    pdf.setFont('Helvetica', 11)
    pdf.drawCentredString(largura / 2, 75, 'Documento demonstrativo de projeto acadêmico — sem validação institucional.')
    pdf.save()
    arquivo.seek(0)
    return arquivo
