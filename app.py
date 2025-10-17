from flask import Flask, render_template, request, redirect, url_for, session
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
from models import db, Aluno, Professor, Mensagem, Disciplina, Historico, Turma, AlunoTurma, Diario, Atividade
from datetime import date
from werkzeug.utils import secure_filename
import os
from flask import send_from_directory

app = Flask(__name__)

UPLOAD_FOLDER = 'uploads'
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///site.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.secret_key = 'sua_chave_secreta_aqui'

db.init_app(app)

def criar_disciplinas_fixas():
    disciplinas_iniciais = [
        {'nome': 'PROJ INTEG MULTIDISCIPLINAR II', 'tipo': 'GR'},
        {'nome': 'ENGENHARIA DE SOFTWARE AGIL', 'tipo': 'GR'},
        {'nome': 'ALGORIT E ESTRUT DADOS PYTHON', 'tipo': 'GR'},
        {'nome': 'PROGRAMACAO ESTRUTURADA EM C', 'tipo': 'GR'},
        {'nome': 'ANALISE E PROJETO DE SISTEMAS', 'tipo': 'GR'}
    ]

    for disc_data in disciplinas_iniciais:
        disciplina_existente = Disciplina.query.filter_by(nome=disc_data['nome']).first()
        if not disciplina_existente:
            nova_disciplina = Disciplina(nome=disc_data['nome'], tipo=disc_data['tipo'])
            db.session.add(nova_disciplina)

    db.session.commit()
    print("Disciplinas fixas criadas com sucesso.")

def criar_usuario_teste():
    professor_teste = Professor.query.filter_by(id_prof='prof123').first()
    if not professor_teste:
        senha_hash = generate_password_hash('senha_prof')
        novo_professor = Professor(
            id_prof='prof123',
            nome='Professor Teste',
            senha=senha_hash
        )
        db.session.add(novo_professor)
        db.session.commit()
        print("Professor de teste 'prof123' criado com sucesso.")

    aluno_teste = Aluno.query.filter_by(ra='12345').first()
    if not aluno_teste:
        senha_hash = generate_password_hash('senha_aluno')
        novo_aluno = Aluno(
            ra='12345',
            nome='Aluno Teste',
            senha=senha_hash
        )
        db.session.add(novo_aluno)
        db.session.commit()
        print("Aluno de teste '12345' criado com sucesso.")

def get_nome_usuario(id, tipo):
    if tipo == 'aluno':
        usuario = Aluno.query.get(id)
    elif tipo == 'professor':
        usuario = Professor.query.get(id)
    
    if usuario:
        return usuario.nome
    else:
        return f"Usuário Desconhecido ({tipo} ID: {id})"

@app.route('/download/<filename>')
def download_atividade(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)
    
@app.route("/turma/<int:turma_id>", methods=['GET', 'POST'])
def gerenciar_turma(turma_id):
    if 'usuario_tipo' not in session or session['usuario_tipo'] != 'professor':
        return redirect(url_for('login'))

    turma = Turma.query.get_or_404(turma_id)
    diario_registros = Diario.query.filter_by(turma_id=turma.id).order_by(Diario.data.desc()).all()
    atividades = Atividade.query.filter_by(turma_id=turma.id).order_by(Atividade.data_upload.desc()).all()

    if request.method == 'POST':
        if 'conteudo' in request.form: 
            data_aula = request.form['data']
            conteudo_aula = request.form['conteudo']
            novo_registro = Diario(turma_id=turma.id, data=date.fromisoformat(data_aula), conteudo=conteudo_aula)
            db.session.add(novo_registro)
            db.session.commit()
            return redirect(url_for('gerenciar_turma', turma_id=turma.id))
        
        elif 'arquivo' in request.files: 
            file = request.files['arquivo']
            if file and file.filename != '':
                filename = secure_filename(file.filename)
                caminho = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                file.save(caminho)

                titulo = request.form['titulo']
                descricao = request.form['descricao']
                nova_atividade = Atividade(
                    turma_id=turma.id,
                    titulo=titulo,
                    descricao=descricao,
                    caminho_arquivo=caminho
                )
                db.session.add(nova_atividade)
                db.session.commit()
                return redirect(url_for('gerenciar_turma', turma_id=turma.id))

    return render_template('gerenciar_turma.html', turma=turma, diario=diario_registros, atividades=atividades)
    
@app.route("/cadastro_turma", methods=['GET', 'POST'])
def cadastro_turma():
    if 'usuario_tipo' not in session or session['usuario_tipo'] != 'professor':
        return redirect(url_for('login'))
    
    professor_logado_id = session['usuario_id']
    disciplinas = Disciplina.query.all()
    alunos = Aluno.query.all()

    if request.method == 'POST':
        nome_turma = request.form['nome_turma']
        disciplina_id = request.form['disciplina_id']
        alunos_selecionados_ids = request.form.getlist('alunos')

        nova_turma = Turma(nome=nome_turma, disciplina_id=disciplina_id, professor_id=professor_logado_id)
        db.session.add(nova_turma)
        db.session.commit()

        for aluno_id in alunos_selecionados_ids:
            relacao_aluno_turma = AlunoTurma(aluno_id=aluno_id, turma_id=nova_turma.id)
            db.session.add(relacao_aluno_turma)
        
        db.session.commit()
        return redirect(url_for('dashboard_professor'))
    
    return render_template('cadastro_turma.html', disciplinas=disciplinas, alunos=alunos)
    
@app.route("/mensagens")
def caixa_de_entrada():
    if 'usuario_id' not in session:
        return redirect(url_for('login'))

    usuario_id = session['usuario_id']
    usuario_tipo = session['usuario_tipo']
    
    mensagens_recebidas = Mensagem.query.filter_by(
        destinatario_id=usuario_id,
        destinatario_tipo=usuario_tipo
    ).order_by(Mensagem.data_envio.desc()).all()
    
    mensagens_formatadas = []
    for msg in mensagens_recebidas:
        remetente_nome = get_nome_usuario(msg.remetente_id, msg.remetente_tipo)
        mensagens_formatadas.append({
            'assunto': msg.assunto,
            'conteudo': msg.conteudo,
            'data_envio': msg.data_envio,
            'remetente': remetente_nome
        })
    
    return render_template('caixa_de_entrada.html', mensagens=mensagens_formatadas)

@app.route("/")
def home():
    return render_template('login.html')

@app.route("/cadastro", methods=['GET', 'POST'])
def cadastro():
    if request.method == 'POST':
        tipo = request.form['tipo_usuario']
        id_ou_ra = request.form['id_ou_ra']
        nome = request.form['nome']
        senha = request.form['senha']
        
        senha_hash = generate_password_hash(senha)

        try:
            if tipo == 'aluno':
                novo_usuario = Aluno(ra=id_ou_ra, nome=nome, senha=senha_hash)
            elif tipo == 'professor':
                novo_usuario = Professor(id_prof=id_ou_ra, nome=nome, senha=senha_hash)
            
            db.session.add(novo_usuario)
            db.session.commit()
            return redirect(url_for('login'))
        
        except Exception as e:
            db.session.rollback()
            return f"Erro ao cadastrar: {e}"

    return render_template('cadastro.html')


@app.route("/login", methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        id_ou_ra = request.form['id_ou_ra']
        senha = request.form['senha']

        aluno = Aluno.query.filter_by(ra=id_ou_ra).first()
        if aluno and check_password_hash(aluno.senha, senha):
            session['usuario_id'] = aluno.id
            session['usuario_tipo'] = 'aluno'
            return redirect(url_for('dashboard_aluno', ra=aluno.ra))

        professor = Professor.query.filter_by(id_prof=id_ou_ra).first()
        if professor and check_password_hash(professor.senha, senha):
            session['usuario_id'] = professor.id
            session['usuario_tipo'] = 'professor'
            return redirect(url_for('dashboard_professor'))

        error = "RA/ID ou senha incorretos. Tente novamente."
        return render_template('login.html', error=error)

    return render_template('login.html')

@app.route("/dashboard/professor")
def dashboard_professor():
    if 'usuario_tipo' not in session or session['usuario_tipo'] != 'professor':
        return redirect(url_for('login'))

    todos_alunos = Aluno.query.all()

    mensagens_recebidas = Mensagem.query.filter_by(
        destinatario_id=session['usuario_id'],
        destinatario_tipo='professor'
    ).count()

    professor_logado = Professor.query.get(session['usuario_id'])

    return render_template('dashboard_professor.html', 
                           alunos=todos_alunos,
                           total_alunos=len(todos_alunos),
                           total_mensagens=mensagens_recebidas,
                           professor=professor_logado)

@app.route("/lancar_notas/<ra>", methods=['GET', 'POST'])
def lancar_notas(ra):
    aluno = Aluno.query.filter_by(ra=ra).first()
    
    if not aluno:
        return "Aluno não encontrado.", 404
    
    disciplinas = Disciplina.query.all()
    
    historico_do_aluno = []
    if aluno.historico:
        for registro in aluno.historico:
            historico_do_aluno.append({
                'disciplina': registro.disciplina_obj.nome,
                'tipo': registro.disciplina_obj.tipo,
                'status': registro.status,
                'np1': registro.np1,
                'np2': registro.np2,
                'faltas': registro.faltas
            })
    
    if request.method == 'POST':
        disciplina_id = request.form['disciplina_id']
        np1 = float(request.form['np1'])
        np2 = float(request.form['np2'])
        faltas = int(request.form['faltas'])
        status = request.form['status']
        
        historico = Historico.query.filter_by(aluno_id=aluno.id, disciplina_id=disciplina_id).first()
        
        if historico:
            historico.np1 = np1
            historico.np2 = np2
            historico.faltas = faltas
            historico.status = status
        else:
            novo_historico = Historico(
                aluno_id=aluno.id,
                disciplina_id=disciplina_id,
                np1=np1,
                np2=np2,
                faltas=faltas,
                status=status
            )
            db.session.add(novo_historico)
            
        try:
            db.session.commit()
            return redirect(url_for('lancar_notas', ra=aluno.ra))
        except Exception as e:
            db.session.rollback()
            return f"Erro ao lançar: {e}", 500

    return render_template('lancar_notas.html', 
                           aluno=aluno, 
                           disciplinas=disciplinas,
                           historico=historico_do_aluno)

@app.route("/logout")
def logout():
    session.pop('usuario_id', None)
    session.pop('usuario_tipo', None)
    return redirect(url_for('login'))

@app.route("/dashboard/aluno/<ra>")
def dashboard_aluno(ra):
    aluno = Aluno.query.filter_by(ra=ra).first()
    
    if not aluno:
        return "Aluno não encontrado.", 404
        
    return render_template('dashboard_aluno.html', aluno=aluno)

@app.route("/enviar_mensagem", methods=['GET', 'POST'])
def enviar_mensagem():
    if 'usuario_id' not in session:
        return redirect(url_for('login'))
        
    if request.method == 'POST':
        assunto = request.form['assunto']
        conteudo = request.form['conteudo']
        destinatario_id = request.form['destinatario_id']
        destinatario_tipo = request.form['destinatario_tipo']
        
        destinatario_id = int(destinatario_id)
        
        nova_mensagem = Mensagem(
            assunto=assunto,
            conteudo=conteudo,
            remetente_id=session['usuario_id'],
            remetente_tipo=session['usuario_tipo'],
            destinatario_id=destinatario_id,
            destinatario_tipo=destinatario_tipo
        )
        
        try:
            db.session.add(nova_mensagem)
            db.session.commit()
            return redirect(url_for('caixa_de_entrada'))
        except Exception as e:
            db.session.rollback()
            return f"Erro ao enviar mensagem: {e}"

    alunos = Aluno.query.all()
    professores = Professor.query.all()
    
    return render_template('enviar_mensagem.html', alunos=alunos, professores=professores)

    alunos = Aluno.query.all()
    professores = Professor.query.all()
    
    return render_template('enviar_mensagem.html', alunos=alunos, professores=professores)


@app.route("/dashboard")
def voltar_para_dashboard():
    if 'usuario_tipo' not in session:
        return redirect(url_for('login'))

    tipo = session['usuario_tipo']
    if tipo == 'aluno':
        aluno = Aluno.query.filter_by(id=session['usuario_id']).first()
        if aluno:
            return redirect(url_for('dashboard_aluno', ra=aluno.ra))
    elif tipo == 'professor':
        return redirect(url_for('dashboard_professor'))

    return redirect(url_for('login'))

@app.route("/gerar_relatorio", methods=['GET', 'POST'])
def gerar_relatorio():
    if 'usuario_tipo' not in session or session['usuario_tipo'] != 'professor':
        return redirect(url_for('login'))

    professor_logado_id = session['usuario_id']
    turmas_do_professor = Turma.query.filter_by(professor_id=professor_logado_id).all()
    
    relatorio_gerado = None

    if request.method == 'POST':
        turma_id = request.form['turma_id']
        turma_selecionada = Turma.query.get_or_404(turma_id)
        
        relatorio_gerado = []
        
        alunos_da_turma = AlunoTurma.query.filter_by(turma_id=turma_id).all()
        
        for aluno_turma in alunos_da_turma:
            aluno = Aluno.query.get(aluno_turma.aluno_id)
            historico = Historico.query.filter_by(aluno_id=aluno.id, disciplina_id=turma_selecionada.disciplina_id).first()
            
            np1 = 'N/A'
            np2 = 'N/A'
            media_final = 'N/A'
            faltas = 'N/A'
            status = 'N/A'
            
            if historico:
                np1 = historico.np1
                np2 = historico.np2
                media_final = f"{(np1 + np2) / 2:.2f}"
                faltas = historico.faltas
                status = historico.status
            
            relatorio_gerado.append({
                'nome_aluno': aluno.nome,
                'ra': aluno.ra,
                'np1': np1,
                'np2': np2,
                'media_final': media_final,
                'faltas': faltas,
                'status': status
            })

    return render_template('gerar_relatorio.html', 
                           turmas=turmas_do_professor,
                           relatorio=relatorio_gerado)

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        criar_disciplinas_fixas()
        criar_usuario_teste() 
    app.run(debug=True)

    