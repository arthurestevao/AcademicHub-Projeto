import os
import click
from flask import Flask, jsonify, request, abort
from dotenv import load_dotenv
from werkzeug.exceptions import HTTPException
from werkzeug.security import generate_password_hash
from sqlalchemy.exc import IntegrityError
from sqlalchemy import text
from banco import bd
from models import Usuario
from controllers.api import api
from repositories import repositorio as repo


def criar_app(config=None):
    load_dotenv()
    app = Flask(__name__)
    app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL')
    app.config['SECRET_KEY'] = os.getenv('SECRET_KEY')
    app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
    app.config['MAX_CONTENT_LENGTH'] = 4 * 1024 * 1024
    if config:
        app.config.update(config)
    if not app.config['SECRET_KEY'] or not app.config['SQLALCHEMY_DATABASE_URI']:
        raise RuntimeError('Configure o arquivo .env.')
    bd.init_app(app)
    app.register_blueprint(api)

    @app.before_request
    def proteger_api():
        if request.path.startswith('/api/') and request.method in ['POST', 'PUT', 'DELETE']:
            if request.headers.get('X-AcademicHub') != 'web':
                abort(403, 'Requisição não autorizada.')

    @app.errorhandler(HTTPException)
    def erro_http(erro):
        return jsonify(erro=erro.description), erro.code

    @app.errorhandler(IntegrityError)
    def erro_banco(erro):
        bd.session.rollback()
        return jsonify(erro='Registro duplicado ou conflito no banco.'), 409

    @app.get('/api/status')
    def status():
        return jsonify(projeto='AcademicHub', status='online')

    @app.cli.command('init-db')
    def init_db():
        bd.create_all()
        print('Tabelas criadas.')

    @app.cli.command('atualizar-banco')
    def atualizar_banco():
        bd.session.execute(text('ALTER TABLE atividades ADD COLUMN IF NOT EXISTS banner TEXT'))
        bd.session.execute(text('ALTER TABLE atividades ADD COLUMN IF NOT EXISTS token VARCHAR(6)'))
        bd.session.execute(text('ALTER TABLE atividades ADD COLUMN IF NOT EXISTS token_validade TIMESTAMP'))
        bd.session.execute(text('ALTER TABLE atividades ADD COLUMN IF NOT EXISTS concluida BOOLEAN NOT NULL DEFAULT FALSE'))
        bd.session.execute(text('ALTER TABLE inscricoes ADD COLUMN IF NOT EXISTS presente BOOLEAN NOT NULL DEFAULT FALSE'))

        bd.session.execute(text("UPDATE atividades SET categoria = 'Jogos' WHERE categoria IN ('Jogo', 'Campeonato')"))
        bd.session.commit()
        print('Banco atualizado. Dados existentes preservados.')

    @app.cli.command('configurar-admin')
    @click.option('--nome', prompt='Nome do administrador')
    @click.option('--email', prompt='E-mail do administrador')
    def configurar_admin(nome, email):
        senha = click.prompt('Senha', hide_input=True, confirmation_prompt=True)
        nome = nome.strip()
        email = email.strip().lower()
        if not nome or len(nome) > 120 or '@' not in email or len(email) > 160 or not 8 <= len(senha) <= 128:
            raise click.ClickException('Informe nome, e-mail e senha de 8 a 128 caracteres.')
        administradores = Usuario.query.filter_by(tipo='admin').all()
        if len(administradores) > 1:
            raise click.ClickException('Existe mais de um administrador; selecione a conta manualmente no banco.')
        admin = administradores[0] if administradores else None
        existente = repo.usuario_por_email(email)
        if existente is not None and (admin is None or existente.id != admin.id):
            raise click.ClickException('Este e-mail pertence a outro usuário.')
        if admin is None:
            admin = Usuario(tipo='admin')
        admin.nome = nome
        admin.email = email
        admin.senha_hash = generate_password_hash(senha)
        repo.salvar(admin)
        click.echo('Administrador configurado com sucesso.')

    return app
