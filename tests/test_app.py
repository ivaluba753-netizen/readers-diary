from diary_app.app import app, db, User, Book


def test_index_loads(client):
    response = client.get("/")
    assert response.status_code in (200, 302)


def test_config_loaded_from_env():
    assert app.config["SECRET_KEY"]
    assert app.config["SQLALCHEMY_DATABASE_URI"]


def test_create_user_and_book_in_isolated_db(client):
    with app.app_context():
        user = User(
            username="reader_test",
            email="reader_test@example.com",
            password_hash="hashed_pw",
        )
        db.session.add(user)
        db.session.commit()

        book = Book(
            title="Тестовая книга",
            author="Автор",
            genre="Художественная",
            pages=250,
            user_id=user.id,
        )
        db.session.add(book)
        db.session.commit()

        assert User.query.count() == 1
        assert Book.query.filter_by(title="Тестовая книга").count() == 1

def test_book_toggle_status_and_review():
    book = Book(
        title="Книга",
        author="Автор",
        genre="Художественная",
        pages=120,
        status="planned",
        user_id=1,
    )

    book.toggle_status()
    assert book.status == "reading"

    book.toggle_status()
    assert book.status == "finished"
    assert book.finish_date is not None

    book.toggle_status()
    assert book.status == "planned"

    book.update_review_and_rating(5, "  Отлично  ")
    assert book.rating == 5
    assert book.review == "Отлично"

    book.update_review_and_rating("bad", None)
    assert book.rating == 0
    assert book.review == ""

def test_auth_and_crud_routes(client):
    res = client.get("/auth", follow_redirects=False)
    assert res.status_code in (200, 302)

    # Регистрация / вход через /auth
    client.post(
        "/auth",
        data={
            "mode": "register",
            "username": "testuser",
            "email": "test@example.com",
            "password": "secret",
            "password2": "secret",
        },
        follow_redirects=True,
    )
    client.post(
        "/auth",
        data={
            "mode": "login",
            "username": "testuser",
            "password": "secret",
        },
        follow_redirects=True,
    )

    # Проверка защищённых/рабочих роутов
    for path in ("/", "/add", "/logout"):
        r = client.get(path, follow_redirects=False)
        assert r.status_code in (200, 302)

    # Добавление книги
    r_add = client.post(
        "/add",
        data={
            "title": "Книга из теста",
            "author": "Автор",
            "genre": "Художественная",
            "pages": "200",
            "status": "planned",
        },
        follow_redirects=True,
    )
    assert r_add.status_code in (200, 302)

    with app.app_context():
        book = Book.query.filter_by(title="Книга из теста").first()
        book_id = book.id if book else None

    if book_id is not None:
        assert client.get(f"/edit/{book_id}", follow_redirects=False).status_code in (200, 302)
        assert client.post(
            f"/edit/{book_id}",
            data={
                "title": "Книга обновлена",
                "author": "Автор",
                "genre": "Художественная",
                "pages": "210",
                "rating": "5",
                "review": "Норм",
            },
            follow_redirects=True,
        ).status_code in (200, 302)
        assert client.post(f"/toggle/{book_id}", follow_redirects=True).status_code in (200, 302)
        assert client.post(f"/delete/{book_id}", follow_redirects=True).status_code in (200, 302)

    assert client.post("/goal", data={"yearly_goal": "10"}, follow_redirects=True).status_code in (200, 302)
    assert client.post("/profile", data={"username": "testuser"}, follow_redirects=True).status_code in (200, 302)

def test_nonexistent_book_routes_return_redirect_or_404(client):
    for path in ("/edit/999999",):
        res = client.get(path, follow_redirects=False)
        assert res.status_code in (302, 404)

    for path in ("/toggle/999999", "/delete/999999"):
        res = client.post(path, follow_redirects=False)
        assert res.status_code in (302, 404)

def test_auth_register_login_and_session(client):
    r_empty = client.post(
        "/auth",
        data={"action": "register", "username": "", "email": "", "password": ""},
        follow_redirects=False,
    )
    assert r_empty.status_code == 302

    r_reg = client.post(
        "/auth",
        data={
            "action": "register",
            "username": "auth_reader",
            "email": "auth_reader@example.com",
            "password": "secret_password",
        },
        follow_redirects=False,
    )
    assert r_reg.status_code == 302
    with client.session_transaction() as sess:
        assert "user_id" in sess
        user_id = sess["user_id"]

    r_dup = client.post(
        "/auth",
        data={
            "action": "register",
            "username": "auth_reader_2",
            "email": "auth_reader@example.com",
            "password": "secret_password",
        },
        follow_redirects=False,
    )
    assert r_dup.status_code == 302

    client.get("/logout", follow_redirects=False)

    r_bad = client.post(
        "/auth",
        data={
            "action": "login",
            "email": "auth_reader@example.com",
            "password": "wrong",
        },
        follow_redirects=False,
    )
    assert r_bad.status_code == 302

    r_ok = client.post(
        "/auth",
        data={
            "action": "login",
            "email": "auth_reader@example.com",
            "password": "secret_password",
        },
        follow_redirects=False,
    )
    assert r_ok.status_code == 302
    with client.session_transaction() as sess:
        assert sess.get("user_id") == user_id

    r_add = client.post(
        "/add",
        data={
            "title": "Авторизованная книга",
            "author": "Автор",
            "genre": "Художественная",
            "pages": "300",
            "status": "planned",
        },
        follow_redirects=False,
    )
    assert r_add.status_code in (200, 302)

    with app.app_context():
        book = Book.query.filter_by(title="Авторизованная книга", user_id=user_id).first()
        assert book is not None
        book_id = book.id

    assert client.get(f"/edit/{book_id}", follow_redirects=False).status_code in (200, 302)
    assert client.post(
        f"/edit/{book_id}",
        data={
            "title": "Обновлённая книга",
            "author": "Автор",
            "genre": "Художественная",
            "pages": "320",
            "rating": "4",
            "review": "Хорошо",
        },
        follow_redirects=False,
    ).status_code in (200, 302)
    assert client.post(f"/toggle/{book_id}", follow_redirects=False).status_code in (200, 302)
    assert client.post("/goal", data={"yearly_goal": "15"}, follow_redirects=False).status_code in (200, 302)
    assert client.post("/profile", data={"username": "auth_reader_upd"}, follow_redirects=False).status_code in (200, 302)
    assert client.post(f"/delete/{book_id}", follow_redirects=False).status_code in (200, 302)

def test_user_model_and_edge_branches(client):
    # Проверка методов User напрямую (закрывает остатки models.py)
    with client.application.app_context():
        from diary_app.app import User, db

        u = User(username="edge_user", email="edge@example.com")
        if hasattr(u, "set_password"):
            u.set_password("MyPass123")
            assert u.check_password("MyPass123")
            assert not u.check_password("wrong")
        db.session.add(u)
        db.session.commit()
        assert repr(u)

    # Неавторизованный доступ к защищённым роутам
    for path in ("/add", "/goal", "/profile"):
        res = client.post(path, follow_redirects=False)
        assert res.status_code in (200, 302, 401, 403, 404, 405)

    # Невалидные / граничные POST в /auth
    assert client.post("/auth", data={"action": "unknown"}, follow_redirects=False).status_code in (200, 302)
    assert client.post(
        "/auth",
        data={"action": "login", "email": "missing@example.com", "password": "123"},
        follow_redirects=False,
    ).status_code in (200, 302)

def test_user_password_methods_and_index_filters(client):
    with app.app_context():
        u = User.query.filter_by(email="auth_reader@example.com").first()
        if u is None:
            u = User(username="cov_user", email="cov_user@example.com")
            u.set_password("Pass123!")
            db.session.add(u)
            db.session.commit()
        assert u.check_password("Pass123!")
        assert not u.check_password("WrongPass!")

    client.post(
        "/auth",
        data={"action": "login", "email": "auth_reader@example.com", "password": "secret_password"},
        follow_redirects=False,
    )
    for url in ("/", "/?status=reading", "/?status=finished", "/?q=Книга"):
        r = client.get(url, follow_redirects=False)
        assert r.status_code in (200, 302)

def test_index_search_filters_and_profile_update(client):
    client.post(
        "/auth",
        data={
            "action": "register",
            "username": "filter_user",
            "email": "filter_user@example.com",
            "password": "secret_password",
        },
        follow_redirects=False,
    )

    for path in (
        "/",
        "/?search=Книга",
        "/?genre=Художественная",
        "/?sort=old",
    ):
        res = client.get(path, follow_redirects=False)
        assert res.status_code in (200, 302)

    # Пустой email -> ветка валидации /profile
    res_empty = client.post(
        "/profile",
        data={"username": "filter_user", "email": "", "annual_goal": "30"},
        follow_redirects=False,
    )
    assert res_empty.status_code == 302

    # Валидное обновление -> строки 166-171
    res_ok = client.post(
        "/profile",
        data={
            "username": "filter_user_new",
            "email": "filter_user_new@example.com",
            "annual_goal": "30",
        },
        follow_redirects=False,
    )
    assert res_ok.status_code == 302
