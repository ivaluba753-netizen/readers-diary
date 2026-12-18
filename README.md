# Читательский дневник

Веб-приложение дневника чтения на Flask и SQLAlchemy.

## Установка и запуск

python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m diary_app.app

## Тесты

pytest --cov=diary_app --cov-report=term-missing --cov-fail-under=80
