import os
import threading
import webbrowser
from datetime import datetime, timedelta, timezone
from pathlib import Path

from dotenv import load_dotenv
load_dotenv()

from flask import Flask, jsonify, render_template, request, redirect, url_for
from flask_jwt_extended import (
    JWTManager, create_access_token, jwt_required, get_jwt_identity
)
from werkzeug.security import generate_password_hash, check_password_hash

from config import Config
from models import db, User, Task
from repositories import UserRepository, TaskRepository
from services.notifications import notify_async
from services.ai import analyze_tasks

def resource_path(relative):
    base = Path(getattr(__import__("sys"), "_MEIPASS", Path(__file__).resolve().parent))
    return base / relative

def create_app(test_config=None):
    app = Flask(
        __name__,
        template_folder=str(resource_path("templates")),
        static_folder=str(resource_path("static"))
    )
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)

    db.init_app(app)
    JWTManager(app)

    with app.app_context():
        db.create_all()
        if app.config.get("CREATE_ADMIN", True):
            admin_email = os.getenv("ADMIN_EMAIL", "admin@example.com")
            if not UserRepository.get_by_email(admin_email):
                UserRepository.create(
                    username="admin",
                    email=admin_email,
                    password=os.getenv("ADMIN_PASSWORD", "ChangeMe123!"),
                    is_admin=True
                )

    @app.get("/")
    def index():
        return redirect(url_for("dashboard"))

    @app.get("/login")
    def login_page():
        return render_template("login.html")

    @app.get("/register")
    def register_page():
        return render_template("register.html")

    @app.get("/dashboard")
    def dashboard():
        return render_template("dashboard.html")

    @app.get("/admin")
    def admin_page():
        return render_template("admin.html")

    @app.post("/api/auth/register")
    def register():
        data = request.get_json(silent=True) or {}
        username = (data.get("username") or "").strip()
        email = (data.get("email") or "").strip().lower()
        password = data.get("password") or ""
        if not username or not email or len(password) < 8:
            return jsonify(error="Укажите имя, email и пароль минимум из 8 символов"), 400
        if UserRepository.get_by_email(email):
            return jsonify(error="Пользователь с таким email уже существует"), 409
        user = UserRepository.create(username, email, password)
        token = create_access_token(identity=str(user.id), expires_delta=timedelta(hours=8))
        return jsonify(access_token=token, user={"id": user.id, "username": user.username}), 201

    @app.post("/api/auth/login")
    def login():
        data = request.get_json(silent=True) or {}
        user = UserRepository.get_by_email((data.get("email") or "").strip().lower())
        if not user or not check_password_hash(user.password_hash, data.get("password") or ""):
            app.logger.warning("Failed login attempt")
            return jsonify(error="Неверный email или пароль"), 401
        token = create_access_token(identity=str(user.id), expires_delta=timedelta(hours=8))
        app.logger.info("User %s authenticated", user.id)
        return jsonify(access_token=token, user={"id": user.id, "username": user.username})

    @app.get("/api/tasks")
    @jwt_required()
    def list_tasks():
        user_id = int(get_jwt_identity())
        return jsonify([task.to_dict() for task in TaskRepository.list_for_user(user_id)])

    @app.post("/api/tasks")
    @jwt_required()
    def create_task():
        user_id = int(get_jwt_identity())
        data = request.get_json(silent=True) or {}
        title = (data.get("title") or "").strip()
        if not title:
            return jsonify(error="Название задачи обязательно"), 400
        task = TaskRepository.create(user_id, title, data.get("description", ""))
        notify_async(f"Создана задача: {task.title}")
        return jsonify(task.to_dict()), 201

    @app.put("/api/tasks/<int:task_id>")
    @jwt_required()
    def update_task(task_id):
        user_id = int(get_jwt_identity())
        data = request.get_json(silent=True) or {}
        status = data.get("status")
        if status not in Task.STATUSES:
            return jsonify(error="Недопустимый статус"), 400
        task = TaskRepository.update_status(task_id, user_id, status)
        if task is None:
            return jsonify(error="Задача не найдена"), 404
        if "description" in data:
            task.description = data.get("description", "")
            db.session.commit()
        notify_async(f"Статус задачи «{task.title}» изменён на {status}")
        return jsonify(task.to_dict())

    @app.delete("/api/tasks/<int:task_id>")
    @jwt_required()
    def delete_task(task_id):
        user_id = int(get_jwt_identity())
        if not TaskRepository.delete(task_id, user_id):
            return jsonify(error="Задача не найдена"), 404
        app.logger.info("Task %s deleted by user %s", task_id, user_id)
        return jsonify(message="Задача удалена")

    @app.post("/api/ai/advice")
    @jwt_required()
    def ai_advice():
        user_id = int(get_jwt_identity())
        data = request.get_json(silent=True) or {}
        title = (data.get("title") or "").strip()
        description = (data.get("description") or "").strip()

        # Если пришла задача из поля — отвечаем именно по ней
        if title:
            result = analyze_tasks([{
                "id": 0,
                "title": title,
                "description": description,
                "status": "in_progress"
            }])
            return jsonify(recommendation=result)

        # Иначе — как раньше, по всем задачам «В работе»
        active = TaskRepository.list_for_user(user_id, status="in_progress")
        result = analyze_tasks([t.to_dict() for t in active])
        return jsonify(recommendation=result)

    @app.get("/api/admin/users")
    @jwt_required()
    def admin_users():
        user = UserRepository.get_by_id(int(get_jwt_identity()))
        if not user or not user.is_admin:
            return jsonify(error="Недостаточно прав"), 403
        return jsonify([u.to_dict() for u in UserRepository.list_all()])

    @app.get("/health")
    def health():
        return jsonify(status="ok")

    return app

app = create_app()

if __name__ == "__main__":
    logging_config = __import__("logging").basicConfig
    logging_config(
        filename="app.log", level=__import__("logging").INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        encoding="utf-8"
    )
    threading.Timer(1.2, lambda: webbrowser.open("http://127.0.0.1:5000/login")).start()
    app.run(host="127.0.0.1", port=5000, debug=False)
