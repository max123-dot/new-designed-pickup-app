from app import app, db
from models import User

with app.app_context():
    users = User.query.all()
    for u in users:
        print(f"ID={u.id}, Role={u.role}, Username='{u.username}'")
