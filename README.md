# 📚 Читательский дневник (Readers Diary)

Веб-приложение дневника чтения на **Flask** и **SQLAlchemy** с единым экраном входа/регистрации, CRUD-операциями для книг, поиском и фильтрацией, оценками/отзывами и учётом годовой цели чтения.

## ✨ Возможности
- 🔐 **Авторизация и сессии:** вход и регистрация через `/auth`, выход через `/logout`, защита приватных маршрутов.
- 📖 **Каталог книг (CRUD):** добавление (`/add`), редактирование (`/edit/<id>`), удаление (`/delete/<id>`), быстрое переключение статуса (`planned` → `reading` → `finished`) через `/toggle/<id>`.
- ⭐ **Отзывы и рейтинги:** сохранение оценки и текста отзыва с валидацией и очисткой лишних пробелов.
- 🎯 **Профиль и цель:** обновление данных пользователя (`/profile`) и годовой цели по книгам (`/goal`).
- ⚙️ **Конфигурация через окружение:** загрузка `SECRET_KEY` и параметров БД через `python-dotenv` и `.env.example`.

## 🛠 Стек
- **Backend:** Python, Flask, Flask-SQLAlchemy (`SQLAlchemy`)
- **Конфигурация:** `python-dotenv`, `config.py`
- **Тестирование:** `pytest`, `pytest-cov` (порог ≥ 80%, актуальное покрытие — **87.96%**)
- **Хранилище:** SQLite (локальные файлы БД и `instance/` исключены в `.gitignore`)

## 📁 Структура проекта
```text
readers-diary/
├── diary_app/     # Приложение: роуты, модели, шаблоны и статика
├── tests/         # Автотесты (conftest.py, test_app.py)
├── docs/          # Скриншоты (index.png, add-book.png, stats.png)
├── config.py      # Конфигурация приложения
├── .env.example   # Пример переменных окружения
├── .gitignore     # Исключения для Git (в т.ч. .env, instance/, *.db)
└── requirements.txt # Зависимости проекта
```[cite: 4, 5]
```

## 🚀 Установка и запуск

1. Создай и активируй виртуальное окружение:
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

2. Установи зависимости:
```powershell
pip install -r requirements.txt
```

3. Создай `.env` на основе `.env.example` и задай ключи:
```powershell
Copy-Item .env.example .env
```

4. Запусти приложение:
```powershell
python -m diary_app.app
```

## 🧪 Тесты и покрытие
```powershell
pytest --cov=diary_app --cov-report=term-missing --cov-fail-under=80
```

## 🖼️ Скриншоты

### Главная страница
![Главная страница](docs/index.png)

---

### Форма добавления книги
![Форма добавления книги](docs/add-book.png)

---

### Статистика
![Статистика](docs/stats.png)


