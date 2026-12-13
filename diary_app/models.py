from datetime import datetime, date
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()


class User(db.Model):
    __tablename__ = 'user'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    annual_goal = db.Column(db.Integer, default=24, nullable=False)

    books = db.relationship('Book', backref='user', lazy=True, cascade="all, delete-orphan")

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def _book_finish_date(self, book):
        if book.finish_date:
            return book.finish_date
        if book.date_added:
            return book.date_added.date()
        return None

    def get_annual_stats(self, year):
        return sum(
            1 for b in self.books
            if b.status == 'finished' and self._book_finish_date(b) and self._book_finish_date(b).year == year
        )

    def get_monthly_stats(self, year):
        counts = [0] * 12
        for b in self.books:
            if b.status == 'finished':
                f_date = self._book_finish_date(b)
                if f_date and f_date.year == year:
                    counts[f_date.month - 1] += 1
        return counts


class Book(db.Model):
    __tablename__ = 'book'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    author = db.Column(db.String(200), nullable=False)
    genre = db.Column(db.String(100), nullable=False)
    pages = db.Column(db.Integer, nullable=False)
    status = db.Column(db.String(20), default='reading', nullable=False)
    rating = db.Column(db.Integer, default=0)
    review = db.Column(db.Text, default='')
    start_date = db.Column(db.Date, nullable=True)
    finish_date = db.Column(db.Date, nullable=True)
    date_added = db.Column(db.DateTime, default=datetime.utcnow)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

    def toggle_status(self):
        if self.status == 'planned':
            self.status = 'reading'
        elif self.status == 'reading':
            self.status = 'finished'
            if not self.finish_date:
                self.finish_date = date.today()
        else:
            self.status = 'planned'

    def update_review_and_rating(self, rating, review):
        try:
            rating_num = int(rating)
        except (ValueError, TypeError):
            rating_num = 0

        self.rating = rating_num if 1 <= rating_num <= 5 else 0
        self.review = (review or '').strip()