from datetime import datetime
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

class Turma(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(100), nullable=False)
    professor_id = db.Column(db.Integer, db.ForeignKey('professor.id'), nullable=False)
    disciplina_id = db.Column(db.Integer, db.ForeignKey('disciplina.id'), nullable=False)
    
    professor = db.relationship('Professor', backref='turmas', lazy=True)
    disciplina = db.relationship('Disciplina', backref='turmas', lazy=True)
    alunos = db.relationship('AlunoTurma', backref='turma', lazy=True)

class AlunoTurma(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    aluno_id = db.Column(db.Integer, db.ForeignKey('aluno.id'), nullable=False)
    turma_id = db.Column(db.Integer, db.ForeignKey('turma.id'), nullable=False)

class Diario(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    turma_id = db.Column(db.Integer, db.ForeignKey('turma.id'), nullable=False)
    data = db.Column(db.Date, nullable=False)
    conteudo = db.Column(db.Text, nullable=False)
    
    turma = db.relationship('Turma', backref='diario', lazy=True)

class Atividade(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    turma_id = db.Column(db.Integer, db.ForeignKey('turma.id'), nullable=False)
    titulo = db.Column(db.String(100), nullable=False)
    descricao = db.Column(db.Text, nullable=True)
    caminho_arquivo = db.Column(db.String(255), nullable=False)
    data_upload = db.Column(db.DateTime, default=datetime.utcnow)

    turma = db.relationship('Turma', backref='atividades', lazy=True)

class Aluno(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    ra = db.Column(db.String(20), unique=True, nullable=False)
    nome = db.Column(db.String(100), nullable=False)
    senha = db.Column(db.String(100), nullable=False)
    historico = db.relationship('Historico', backref='aluno_historico', lazy=True)

class Professor(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    id_prof = db.Column(db.String(20), unique=True, nullable=False)
    nome = db.Column(db.String(100), nullable=False)
    senha = db.Column(db.String(100), nullable=False)

class Disciplina(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(100), nullable=False)
    tipo = db.Column(db.String(50), nullable=False)
    
    def __repr__(self):
        return f"<Disciplina {self.nome}>"

class Historico(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    
    aluno_id = db.Column(db.Integer, db.ForeignKey('aluno.id'), nullable=False)
    disciplina_id = db.Column(db.Integer, db.ForeignKey('disciplina.id'), nullable=False)
    
    np1 = db.Column(db.Float, default=0.0)
    np2 = db.Column(db.Float, default=0.0)
    faltas = db.Column(db.Integer, default=0)
    status = db.Column(db.String(20), default='Cursando') 

    disciplina_obj = db.relationship('Disciplina', backref='historicos', lazy=True)
    
    def __repr__(self):
        return f"<Historico Aluno:{self.aluno_id} Disciplina:{self.disciplina_id}>"

class Mensagem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    assunto = db.Column(db.String(100), nullable=False)
    conteudo = db.Column(db.Text, nullable=False)
    remetente_id = db.Column(db.Integer, nullable=False)
    remetente_tipo = db.Column(db.String(20), nullable=False) 
    destinatario_id = db.Column(db.Integer, nullable=False)
    destinatario_tipo = db.Column(db.String(20), nullable=False) 
    data_envio = db.Column(db.DateTime, default=datetime.utcnow)
