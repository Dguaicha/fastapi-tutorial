# FastAPI Posts API

A backend learning project built with FastAPI, SQLAlchemy, PostgreSQL, Alembic, and JWT authentication. It includes user registration and login, authenticated post operations, and voting routes.

## Requirements

- Python 3
- PostgreSQL

## Run locally

1. Create a PostgreSQL database for the project.
2. Create and activate a virtual environment.
3. Install dependencies:

   ~~~bash
   python -m pip install -r requirements.txt
   ~~~

4. Copy **.env.example** to **.env** and set the local database values and a random signing key.
5. Apply migrations and start the API:

   ~~~bash
   alembic upgrade head
   uvicorn app.main:app --reload
   ~~~

The interactive API documentation is available at http://127.0.0.1:8000/docs.

## Project layout

- **app/routers/** — post, user, authentication, and vote endpoints
- **app/models.py** and **app/schemas.py** — database models and API contracts
- **alembic/** — database migrations
- **BACKEND_LEARNING_GUIDE.md** — a detailed explanation of the current implementation

## Security and scope

This is a learning project, not a production service. Do not use real personal data. The app records a post owner and checks ownership for updates and deletes. Reads of the post list and individual posts are available to any authenticated user. Keep **.env** out of version control; the committed example contains placeholders only. No automated test suite is included yet.
