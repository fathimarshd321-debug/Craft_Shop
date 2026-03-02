from app import app, db, User

with app.app_context():
    old_user = User.query.filter_by(username="user").first()
    if old_user:
        db.session.delete(old_user)
        db.session.commit()
        print("Old user deleted")

    db.session.add(User(username="user", password="1234", role="user"))
    db.session.commit()
    print("New user added!")

    u = User.query.filter_by(username="user").first()
    print(f"Username: {u.username} | Password: {u.password} | Role: {u.role}")