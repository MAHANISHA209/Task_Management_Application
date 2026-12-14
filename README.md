# TaskFlow - Task Management Application

A responsive Flask task manager with user registration, login, and task CRUD.

## Features
- User registration and login with hashed passwords
- Each user can access only their own tasks
- Create, view, edit, update status, and delete tasks
- Task summary counts and responsive layout
- SQLite database created automatically

## Run locally
1. Install Python 3.
2. Open this folder in VS Code.
3. Create and activate a virtual environment (optional but recommended).
4. Install dependencies: `pip install -r requirements.txt`
5. Start the app: `python app.py`
6. Open `http://127.0.0.1:5000`

## Deployment
For Render, use build command `pip install -r requirements.txt` and start command `gunicorn app:app`.
Set a secure `SECRET_KEY` environment variable and update `app.py` to read it before public deployment.
URL:https://task-management-application-1-gzqa.onrender.com
