import os
import sys
from datetime import datetime, date
from flask import Flask, render_template, request, redirect, url_for, session, flash
from sqlalchemy import text, inspect
try:
    from diary_app.models import db, User, Book
except ImportError:
    from models import db, User, Book


ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from config import Config

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

DEFAULT_GENRES = [
    'Художественная',
    'Нон-фикшн',
    'Психология',
    'Бизнес',
    'Фантастика',
    'Детектив',
    'История',
    'Биография',
    'Саморазвитие',
]

app = Flask(__name__)
app.config.from_object(Config)

if not app.config.get('SQLALCHEMY_DATABASE_URI'):
    app.config['SQLALCHEMY_DATABASE_URI'] = f"sqlite:///{os.path.join(BASE_DIR, 'database.db')}"

db.init_app(app)


def ensure_schema():
    db.create_all()
    inspector = inspect(db.engine)

    user_cols = {c['name'] for c in inspector.get_columns('user')}
    if 'annual_goal' not in user_cols:
        db.session.execute(text("ALTER TABLE user ADD COLUMN annual_goal INTEGER NOT NULL DEFAULT 24"))
        db.session.commit()

    book_cols = {c['name'] for c in inspector.get_columns('book')}
    if 'start_date' not in book_cols:
        db.session.execute(text("ALTER TABLE book ADD COLUMN start_date DATE"))
        db.session.commit()
    if 'finish_date' not in book_cols:
        db.session.execute(text("ALTER TABLE book ADD COLUMN finish_date DATE"))
        db.session.commit()


def get_current_user():
    user_id = session.get('user_id')
    if not user_id:
        return None
    user = db.session.get(User, user_id)
    if not user:
        session.pop('user_id', None)
    return user


def to_int(value, default=0):
    try:
        return int(value)
    except (ValueError, TypeError):
        return default


def parse_date(value):
    if not value:
        return None
    try:
        return datetime.strptime(value.strip(), '%Y-%m-%d').date()
    except ValueError:
        return None


@app.route('/')
def index():
    user = get_current_user()
    if not user:
        return redirect(url_for('auth'))

    search = request.args.get('search', '').strip()
    genre_filter = request.args.get('genre', 'all')
    sort_by = request.args.get('sort', 'new')

    query = Book.query.filter_by(user_id=user.id)

    if search:
        like_q = f"%{search}%"
        query = query.filter(
            db.or_(Book.title.like(like_q), Book.author.like(like_q), Book.genre.like(like_q))
        )

    if genre_filter != 'all':
        query = query.filter_by(genre=genre_filter)

    order = Book.date_added.asc() if sort_by == 'old' else Book.date_added.desc()
    books = query.order_by(order).all()

    user_genres = {b.genre for b in user.books if b.genre}
    all_genres = sorted(set(DEFAULT_GENRES) | user_genres)

    current_year = datetime.now().year
    finished_books = [b for b in user.books if b.status == 'finished']

    total_finished = user.get_annual_stats(current_year)
    monthly_counts = user.get_monthly_stats(current_year)
    max_month_count = max(monthly_counts) if monthly_counts else 0

    total_pages = sum(b.pages for b in finished_books)
    reading_now = sum(1 for b in user.books if b.status == 'reading')
    planned_count = sum(1 for b in user.books if b.status == 'planned')
    annual_goal = user.annual_goal or 24

    rated_books = [b for b in finished_books if b.rating > 0]
    avg_rating = round(sum(b.rating for b in rated_books) / len(rated_books), 1) if rated_books else "—"

    return render_template(
        'index.html',
        user=user,
        books=books,
        all_genres=all_genres,
        current_year=current_year,
        annual_goal=annual_goal,
        total_finished=total_finished,
        monthly_counts=monthly_counts,
        max_month_count=max_month_count,
        total_pages=total_pages,
        reading_now=reading_now,
        planned_count=planned_count,
        avg_rating=avg_rating,
        search=search,
        genre_filter=genre_filter,
        sort=sort_by
    )


@app.route('/profile', methods=['POST'])
def update_profile():
    user = get_current_user()
    if not user:
        return redirect(url_for('auth'))

    username = request.form.get('username', '').strip()
    email = request.form.get('email', '').strip()
    goal = to_int(request.form.get('annual_goal'), user.annual_goal or 24)

    if not username or not email:
        flash('Имя и Email не могут быть пустыми.', 'danger')
        return redirect(url_for('index'))

    existing = User.query.filter(User.email == email, User.id != user.id).first()
    if existing:
        flash('Этот Email уже занят другим пользователем.', 'danger')
        return redirect(url_for('index'))

    user.username = username
    user.email = email
    user.annual_goal = goal if goal >= 1 else 1
    db.session.commit()
    flash('Профиль и цель обновлены.', 'success')
    return redirect(url_for('index'))


@app.route('/goal', methods=['POST'])
def update_goal():
    user = get_current_user()
    if not user:
        return redirect(url_for('auth'))

    goal = to_int(request.form.get('annual_goal'), user.annual_goal or 24)
    user.annual_goal = goal if goal >= 1 else 1
    db.session.commit()
    return redirect(url_for('index'))


@app.route('/auth', methods=['GET', 'POST'])
def auth():
    if request.method == 'POST':
        action = request.form.get('action')
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')

        if action == 'register':
            username = request.form.get('username', '').strip()
            if not username or not email or not password:
                flash('Заполните все поля.', 'danger')
                return redirect(url_for('auth'))

            if User.query.filter_by(email=email).first():
                flash('Пользователь с таким Email уже существует.', 'danger')
                return redirect(url_for('auth'))

            user = User(username=username, email=email)
            user.set_password(password)
            db.session.add(user)
            db.session.commit()

            session['user_id'] = user.id
            return redirect(url_for('index'))

        if action == 'login':
            user = User.query.filter_by(email=email).first()
            if user and user.check_password(password):
                session['user_id'] = user.id
                return redirect(url_for('index'))

            flash('Неверный Email или пароль.', 'danger')
            return redirect(url_for('auth'))

    return render_template('auth.html')


@app.route('/add', methods=['GET', 'POST'])
def add_book():
    user = get_current_user()
    if not user:
        return redirect(url_for('auth'))

    if request.method == 'POST':
        status = request.form.get('status', 'planned')
        start_dt = parse_date(request.form.get('start_date'))
        finish_dt = parse_date(request.form.get('finish_date'))
        if status == 'finished' and not finish_dt:
            finish_dt = date.today()

        book = Book(
            title=request.form.get('title', '').strip(),
            author=request.form.get('author', '').strip(),
            genre=request.form.get('genre', '').strip(),
            pages=to_int(request.form.get('pages'), 0),
            status=status,
            start_date=start_dt,
            finish_date=finish_dt,
            user_id=user.id
        )
        book.update_review_and_rating(request.form.get('rating'), request.form.get('review'))
        db.session.add(book)
        db.session.commit()
        return redirect(url_for('index'))

    return render_template('add_book.html', genres=DEFAULT_GENRES)


@app.route('/edit/<int:id>', methods=['GET', 'POST'])
def edit_book(id):
    user = get_current_user()
    if not user:
        return redirect(url_for('auth'))

    book = db.session.get(Book, id)
    if not book or book.user_id != user.id:
        return redirect(url_for('index'))

    if request.method == 'POST':
        status = request.form.get('status', 'planned')
        start_dt = parse_date(request.form.get('start_date'))
        finish_dt = parse_date(request.form.get('finish_date'))
        if status == 'finished' and not finish_dt:
            finish_dt = date.today()

        book.title = request.form.get('title', '').strip()
        book.author = request.form.get('author', '').strip()
        book.genre = request.form.get('genre', '').strip()
        book.pages = to_int(request.form.get('pages'), 0)
        book.status = status
        book.start_date = start_dt
        book.finish_date = finish_dt
        book.update_review_and_rating(request.form.get('rating'), request.form.get('review'))
        db.session.commit()
        return redirect(url_for('index'))

    genres = sorted(set(DEFAULT_GENRES) | ({book.genre} if book.genre else set()))
    return render_template('edit_book.html', book=book, genres=genres)


@app.route('/toggle/<int:id>', methods=['POST'])
def toggle_book(id):
    user = get_current_user()
    if not user:
        return redirect(url_for('auth'))

    book = db.session.get(Book, id)
    if book and book.user_id == user.id:
        book.toggle_status()
        db.session.commit()

    return redirect(url_for('index'))


@app.route('/delete/<int:id>', methods=['POST'])
def delete_book(id):
    user = get_current_user()
    if not user:
        return redirect(url_for('auth'))

    book = db.session.get(Book, id)
    if book and book.user_id == user.id:
        db.session.delete(book)
        db.session.commit()

    return redirect(url_for('index'))


@app.route('/logout')
def logout():
    session.pop('user_id', None)
    return redirect(url_for('auth'))


if __name__ == '__main__':
    with app.app_context():
        ensure_schema()
    app.run(debug=True)