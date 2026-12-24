from werkzeug.security import generate_password_hash
from models import db, User, Task

class UserRepository:
    @staticmethod
    def get_by_email(email):
        return User.query.filter_by(email=email).first()

    @staticmethod
    def get_by_id(user_id):
        return db.session.get(User, user_id)

    @staticmethod
    def create(username, email, password, is_admin=False):
        user = User(username=username, email=email,
                    password_hash=generate_password_hash(password),
                    is_admin=is_admin)
        db.session.add(user)
        db.session.commit()
        return user

    @staticmethod
    def list_all():
        return User.query.order_by(User.id).all()

class TaskRepository:
    @staticmethod
    def list_for_user(user_id, status=None):
        query = Task.query.filter_by(user_id=user_id)
        if status:
            query = query.filter_by(status=status)
        return query.order_by(Task.created_at.desc()).all()

    @staticmethod
    def create(user_id, title, description=""):
        task = Task(user_id=user_id, title=title,
                    description=description, status="todo")
        db.session.add(task)
        db.session.commit()
        return task

    @staticmethod
    def update_status(task_id, user_id, status):
        task = Task.query.filter_by(id=task_id, user_id=user_id).first()
        if task is None:
            return None
        task.status = status
        db.session.commit()
        return task

    @staticmethod
    def delete(task_id, user_id):
        task = Task.query.filter_by(id=task_id, user_id=user_id).first()
        if task is None:
            return False
        db.session.delete(task)
        db.session.commit()
        return True
