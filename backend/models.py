from banco import bd


class Usuario(bd.Model):
    __tablename__ = 'usuarios'
    id = bd.Column(bd.Integer, primary_key=True)
    nome = bd.Column(bd.String(120), nullable=False)
    email = bd.Column(bd.String(160), unique=True, nullable=False)
    senha_hash = bd.Column(bd.String(255), nullable=False)
    tipo = bd.Column(bd.String(20), default='estudante', nullable=False)

    def dados(self):
        return {'id': self.id, 'nome': self.nome, 'email': self.email, 'tipo': self.tipo}


class Atividade(bd.Model):
    __tablename__ = 'atividades'
    id = bd.Column(bd.Integer, primary_key=True)
    titulo = bd.Column(bd.String(150), nullable=False)
    categoria = bd.Column(bd.String(30), nullable=False)
    descricao = bd.Column(bd.Text, nullable=False)
    local = bd.Column(bd.String(120), nullable=False)
    inicio = bd.Column(bd.DateTime, nullable=False)
    carga_horaria = bd.Column(bd.Integer, nullable=False)
    vagas = bd.Column(bd.Integer, nullable=False)
    banner = bd.Column(bd.Text, nullable=True)
    token = bd.Column(bd.String(6))
    token_validade = bd.Column(bd.DateTime)
    concluida = bd.Column(bd.Boolean, default=False, nullable=False)
    inscricoes = bd.relationship('Inscricao', backref='atividade', cascade='all, delete-orphan')

    def dados(self, admin=False):
        dados = {
            'id': self.id, 'titulo': self.titulo, 'categoria': self.categoria,
            'descricao': self.descricao, 'local': self.local,
            'inicio': self.inicio.isoformat(timespec='minutes'),
            'carga_horaria': self.carga_horaria, 'vagas': self.vagas,
            'vagas_disponiveis': self.vagas - len(self.inscricoes),
            'banner': self.banner, 'concluida': self.concluida
        }
        if admin:
            dados['token'] = self.token
            dados['token_validade'] = self.token_validade.isoformat() if self.token_validade else None
        return dados


class Inscricao(bd.Model):
    __tablename__ = 'inscricoes'
    __table_args__ = (bd.UniqueConstraint('usuario_id', 'atividade_id'),)
    id = bd.Column(bd.Integer, primary_key=True)
    usuario_id = bd.Column(bd.Integer, bd.ForeignKey('usuarios.id'), nullable=False)
    atividade_id = bd.Column(bd.Integer, bd.ForeignKey('atividades.id'), nullable=False)
    presente = bd.Column(bd.Boolean, default=False, nullable=False)
    usuario = bd.relationship('Usuario')
