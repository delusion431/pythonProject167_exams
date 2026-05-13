import os


print("Начинаю сборку проекта...")


# Весь код проекта зашит здесь
files = {
    "requirements.txt": """Flask>=3.0.0
Flask-SQLAlchemy>=3.1.1
Flask-Login>=0.6.3
Werkzeug>=3.0.0
requests""",


    "models.py": """from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin


db = SQLAlchemy()


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    subjects = db.relationship('Subject', backref='student', lazy=True)


class Subject(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    topics = db.relationship('Topic', backref='subject', lazy=True)


class Topic(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(150), nullable=False)
    is_done = db.Column(db.Boolean, default=False)
    file_path = db.Column(db.String(200), nullable=True)
    subject_id = db.Column(db.Integer, db.ForeignKey('subject.id'), nullable=False)
""",


    "cloud_storage.py": """import os
from werkzeug.utils import secure_filename


class CloudStorageMock:
    def __init__(self, upload_folder):
        self.upload_folder = upload_folder
        if not os.path.exists(self.upload_folder):
            os.makedirs(self.upload_folder)


    def upload_file(self, file):
        if file and file.filename:
            filename = secure_filename(file.filename)
            save_path = os.path.join(self.upload_folder, filename)
            file.save(save_path)
            return f"/static/uploads/{filename}"
        return None
""",


    "app.py": """import requests
from flask import Flask, render_template, request, redirect, url_for, flash
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from models import db, User, Subject, Topic
from cloud_storage import CloudStorageMock


app = Flask(__name__)
app.config['SECRET_KEY'] = 'final-project-key-2026'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///ege_planner.db'
app.config['UPLOAD_FOLDER'] = 'static/uploads'


cloud_service = CloudStorageMock(app.config['UPLOAD_FOLDER'])


db.init_app(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


def get_fact():
    try:
        r = requests.get("http://numbersapi.com/random/trivia", timeout=2)
        return r.text if r.status_code == 200 else "Успехов в подготовке!"
    except:
        return "Время учиться!"


@app.route('/')
@login_required
def index():
    filter_by = request.args.get('filter', 'all')
    subs = Subject.query.filter_by(user_id=current_user.id).all()
    return render_template('index.html', subjects=subs, fact=get_fact(), filter_by=filter_by)


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        u, p = request.form.get('username'), request.form.get('password')
        if User.query.filter_by(username=u).first():
            flash('Логин занят')
            return redirect(url_for('register'))
        new_user = User(username=u, password=generate_password_hash(p))
        db.session.add(new_user)
        db.session.commit()
        db.session.add(Subject(name='Русский язык', user_id=new_user.id))
        db.session.add(Subject(name='Математика', user_id=new_user.id))
        db.session.commit()
        return redirect(url_for('login'))
    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        user = User.query.filter_by(username=request.form.get('username')).first()
        if user and check_password_hash(user.password, request.form.get('password')):
            login_user(user)
            return redirect(url_for('index'))
        flash('Ошибка входа')
    return render_template('login.html')


@app.route('/add_topic/<int:subject_id>', methods=['POST'])
@login_required
def add_topic(subject_id):
    file = request.files.get('file')
    cloud_url = cloud_service.upload_file(file)
    new_t = Topic(title=request.form.get('title'), file_path=cloud_url, subject_id=subject_id)
    db.session.add(new_t)
    db.session.commit()
    return redirect(url_for('index'))


@app.route('/toggle/<int:topic_id>')
@login_required
def toggle_topic(topic_id):
    t = Topic.query.get_or_404(topic_id)
    t.is_done = not t.is_done
    db.session.commit()
    return redirect(url_for('index'))


@app.route('/logout')
def logout():
    logout_user()
    return redirect(url_for('login'))


if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)
""",


    "templates/base.html": """<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <title>EGE Planner Pro</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
</head>
<body class="bg-light">
    <nav class="navbar navbar-dark bg-dark mb-4 shadow-sm">
        <div class="container">
            <a class="navbar-brand" href="/">📈 EGE Planner</a>
            {% if current_user.is_authenticated %}
                <a href="/logout" class="btn btn-outline-danger btn-sm">Выход ({{ current_user.username }})</a>
            {% endif %}
        </div>
    </nav>
    <div class="container">
        {% with messages = get_flashed_messages() %}
          {% if messages %}
            {% for message in messages %}
              <div class="alert alert-warning">{{ message }}</div>
            {% endfor %}
          {% endif %}
        {% endwith %}
        {% block content %}{% endblock %}
    </div>
</body>
</html>""",


    "templates/index.html": """{% extends 'base.html' %}
{% block content %}
<div class="card mb-4 border-0 shadow-sm">
    <div class="card-body py-2 small text-primary italic text-center">
        📖 Факт дня: {{ fact }}
    </div>
</div>


<div class="d-flex justify-content-between mb-3">
    <h3>Моя подготовка</h3>
    <div class="btn-group">
        <a href="/?filter=all" class="btn btn-sm btn-outline-dark {% if filter_by == 'all' %}active{% endif %}">Все</a>
        <a href="/?filter=pending" class="btn btn-sm btn-outline-dark {% if filter_by == 'pending' %}active{% endif %}">В процессе</a>
        <a href="/?filter=done" class="btn btn-sm btn-outline-dark {% if filter_by == 'done' %}active{% endif %}">Готово</a>
    </div>
</div>


<div class="row">
    {% for s in subjects %}
    <div class="col-md-6 mb-4">
        <div class="card h-100 border-0 shadow-sm">
            <div class="card-header bg-primary text-white border-0">{{ s.name }}</div>
            <div class="card-body">
                <ul class="list-group list-group-flush mb-3">
                    {% for t in s.topics %}
                        {% if filter_by == 'all' or (filter_by == 'done' and t.is_done) or (filter_by == 'pending' and not t.is_done) %}
                        <li class="list-group-item d-flex justify-content-between align-items-center px-0">
                            <span class="{% if t.is_done %}text-decoration-line-through text-muted{% endif %}">{{ t.title }}</span>
                            <div>
                                {% if t.file_path %}
                                    <a href="{{ t.file_path }}" class="badge bg-info text-decoration-none" target="_blank">📄</a>
                                {% endif %}
                                <a href="/toggle/{{ t.id }}" class="btn btn-sm">{% if t.is_done %}✅{% else %}⏳{% endif %}</a>
                            </div>
                        </li>
                        {% endif %}
                    {% endfor %}
                </ul>
                <form action="/add_topic/{{ s.id }}" method="POST" enctype="multipart/form-data" class="mt-auto">
                    <div class="mb-2">
                        <input type="text" name="title" class="form-control form-control-sm" placeholder="Название темы" required>
                    </div>
                    <div class="input-group input-group-sm">
                        <input type="file" name="file" class="form-control">
                        <button class="btn btn-success" type="submit">Добавить</button>
                    </div>
                </form>
            </div>
        </div>
    </div>
    {% endfor %}
</div>
{% endblock %}""",


    "templates/login.html": """{% extends 'base.html' %}
{% block content %}
<div class="row justify-content-center mt-5">
    <div class="col-md-4">
        <div class="card shadow border-0">
            <div class="card-body">
                <h4 class="text-center mb-4">Вход</h4>
                <form method="POST">
                    <div class="mb-3"><input type="text" name="username" class="form-control" placeholder="Логин" required></div>
                    <div class="mb-3"><input type="password" name="password" class="form-control" placeholder="Пароль" required></div>
                    <button class="btn btn-primary w-100" type="submit">Войти</button>
                </form>
                <div class="text-center mt-3"><a href="/register" class="small">Нет аккаунта? Регистрация</a></div>
            </div>
        </div>
    </div>
</div>
{% endblock %}""",


    "templates/register.html": """{% extends 'base.html' %}
{% block content %}
<div class="row justify-content-center mt-5">
    <div class="col-md-4">
        <div class="card shadow border-0">
            <div class="card-body">
                <h4 class="text-center mb-4">Регистрация</h4>
                <form method="POST">
                    <div class="mb-3"><input type="text" name="username" class="form-control" placeholder="Придумайте логин" required></div>
                    <div class="mb-3"><input type="password" name="password" class="form-control" placeholder="Придумайте пароль" required></div>
                    <button class="btn btn-success w-100" type="submit">Зарегистрироваться</button>
                </form>
                <div class="text-center mt-3"><a href="/login" class="small">Уже есть аккаунт? Войти</a></div>
            </div>
        </div>
    </div>
</div>
{% endblock %}"""
}


# Создаем файлы и папки
for file_path, content in files.items():
    dir_name = os.path.dirname(file_path)
    if dir_name and not os.path.exists(dir_name):
        os.makedirs(dir_name)
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(content.strip())


print("✅ Проект успешно собран!")
print("-" * 30)
print("Теперь открой терминал в этой папке и введи:")
print("1. pip install -r requirements.txt")
print("2. python app.py")