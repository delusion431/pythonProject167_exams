import requests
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