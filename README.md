# Flask Student Records

A small Flask application for account registration, login, and managing student records.

## Run locally

1. Create and activate a Python virtual environment.
2. Install dependencies with `pip install -r requirements.txt`.
3. Set a private `SECRET_KEY` environment variable before using the app beyond local practice.
4. Run `python app.py` and open the local address printed by Flask.

The SQLite database is created in `instance/app.db` on startup. Set `FLASK_DEBUG=1` only during local development.

## Roles and profiles

New accounts are assigned the `viewer` role and can view student records. Only users with the `admin` role can add or delete records. To promote a trusted account, open a Python shell in the project environment and run:

```python
from app import app
from models import db, User

with app.app_context():
    user = db.session.execute(db.select(User).filter_by(email="admin@example.com")).scalar_one()
    user.role = "admin"
    db.session.commit()
```

Signed-in users can update their display name and JPG, JPEG, or PNG profile picture from the Profile page. Uploads are limited to 5 MB and stored in `static/uploads`.
