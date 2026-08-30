# Your FastAPI Backend: the Mental Model

This is a study guide for the code currently in `app/`. It describes what **your project does now**: a small post API backed by PostgreSQL, with user accounts, password hashing, login, and JWT-protected post endpoints.

The course you are following is *Python API Development – Comprehensive Course for Beginners*. Use this file as the explanation behind the code rather than a second set of instructions to copy.

## The one idea to keep forever

**A backend receives a request, decides whether it is valid and allowed, performs a safe change or lookup in persistent data, then returns a deliberate response.**

Everything in this project has one job in that sentence:

```text
Client / Postman
       | HTTP request (method, URL, headers, body)
       v
FastAPI router (which endpoint?)
       | validates input + resolves dependencies
       v
Authentication (who is making this request?)
       |                        
       v
SQLAlchemy session (talk to the database)
       v
PostgreSQL (durable source of truth)
       |
       v
Pydantic response schema (what may leave the API?)
       v
HTTP response / JSON
```

Think of an endpoint as a tiny, explicit business rule. For example, `POST /posts/` means: “an authenticated person may submit valid post data; save it; return the created post.”

## What you have built

| Capability | Where it lives | Why it exists |
| --- | --- | --- |
| App startup and router registration | `app/main.py` | Creates the FastAPI app and connects the feature modules to it. |
| Database engine and per-request session | `app/database.py` | Gives request handlers a safe way to communicate with PostgreSQL. |
| Database tables | `app/models.py` | Defines the stored shape of `posts` and `users`. |
| HTTP input/output contracts | `app/schemas.py` | Validates incoming JSON/form data and prevents sensitive fields from leaving. |
| Post endpoints | `app/routers/post.py` | Creates, reads, updates, and deletes posts. |
| User endpoints | `app/routers/user.py` | Registers users and fetches a safe public representation. |
| Login endpoint | `app/routers/auth.py` | Checks credentials and gives a valid user a signed access token. |
| Password helpers | `app/utils.py` | Hashes passwords and verifies them without ever decrypting a password. |
| Token helpers and protected-route dependency | `app/oauth2.py` | Creates/verifies JWTs and identifies the current user. |

The `routers/` split is not just organization. It lets `main.py` stay the composition root: it assembles independent features instead of becoming one giant file.

## HTTP: the language your API speaks

A client sends an HTTP request made from four important pieces:

| Piece | Example | Meaning |
| --- | --- | --- |
| Method | `GET`, `POST`, `PUT`, `DELETE` | The operation being requested. |
| Path | `/posts/3` | The resource or collection being addressed. |
| Headers | `Authorization: Bearer <token>` | Metadata, including credentials. |
| Body | `{"title": "...", "content": "..."}` | The submitted data (usually JSON). |

Your current API exposes these routes:

| Request | What it does | Auth required? |
| --- | --- | --- |
| `GET /` | Returns a welcome message. | No |
| `POST /users/` | Registers a user, storing a password hash. | No |
| `GET /users/{id}` | Returns one user without their password. | No |
| `POST /login` | Verifies login credentials and returns a JWT. | No |
| `GET /posts/` | Returns every post. | Yes |
| `POST /posts/` | Creates a post. | Yes |
| `GET /posts/{id}` | Returns one post. | Yes |
| `PUT /posts/{id}` | Replaces the submitted post fields. | Yes |
| `DELETE /posts/{id}` | Deletes a post. | Yes |

Status codes are part of the contract, not decoration:

- `201 Created`: a user or post was successfully created.
- `204 No Content`: deletion succeeded; there is intentionally no response body.
- `401 Unauthorized`: authentication was missing or the token could not be trusted. In HTTP language it really means “not authenticated.”
- `403 Forbidden`: the supplied login credentials were rejected. Later, `403` is also useful for “authenticated, but not allowed.”
- `404 Not Found`: the requested id does not exist.
- `422 Unprocessable Content`: FastAPI/Pydantic rejected malformed or incomplete input before your endpoint function ran.

## FastAPI: routing, typing, and dependencies

`FastAPI()` creates the application object. Decorators such as `@router.post("/")` register a Python function as the handler for a particular HTTP method and path. `APIRouter` groups related handlers, while `app.include_router(...)` plugs the group into the application.

The annotations on endpoint parameters are executable API contracts, not mere comments:

```python
def create_post(
    post: schemas.PostCreate,
    db: Session = Depends(get_db),
    current_user = Depends(oauth2.get_current_user),
):
```

- `post: schemas.PostCreate`: FastAPI reads the JSON body, validates it using Pydantic, and gives you a Python object. Invalid data never reaches your business logic.
- `Depends(get_db)`: FastAPI runs `get_db`, gives its yielded database session to this handler, and guarantees cleanup afterward.
- `Depends(get_current_user)`: FastAPI authenticates the request before this handler runs. If authentication fails, it returns the error immediately.

This is **dependency injection**: declare what an endpoint needs, and FastAPI supplies it. It makes shared concerns (database access, authentication, later pagination or permissions) reusable and testable.

`response_model=...` is equally important. It documents the response in `/docs`, validates/serializes the result, and filters fields that must not be exposed. A `UserOut` response deliberately has no `password`, even though the database `User` record does.

## Pydantic schemas: the API’s border guard

Schemas in `schemas.py` describe data that crosses the network boundary. Database models and schemas are intentionally different things.

| Schema | Used for | Why it has that shape |
| --- | --- | --- |
| `PostBase` | Shared post fields | Avoids repeating `title`, `content`, and `published`. |
| `PostCreate` | Incoming create/update body | A client supplies content, not database-generated `id` or `created_at`. |
| `Post` | Outgoing post response | Includes server-created `id` and timestamp. |
| `UserCreate` | Registration input | Accepts an email and plaintext password only long enough to hash it. |
| `UserOut` | User response | Excludes password/hash. This is a security boundary. |
| `UserLogin` | A JSON-login shape | Present as a concept, although `/login` currently uses OAuth2 form input instead. |
| `Token` | Login response | Guarantees `access_token` and its `token_type`. |
| `TokenData` | Decoded token identity | Holds the user id extracted from a trusted token. |

`EmailStr` adds email-format validation. `published: bool = True` supplies a default if the client omits that field.

### A version note you should understand

Your installed Pydantic is version 2, while this course code uses the older Pydantic v1 configuration spelling:

```python
class Config:
    orm_model = True
```

The durable concept is: *an output schema must be allowed to read attributes from an ORM object such as `models.Post`.* In Pydantic v2, that setting is `from_attributes = True` (usually written with `model_config = ConfigDict(from_attributes=True)`). If output serialization complains about receiving a SQLAlchemy object, this version mismatch is likely why. Do not mistake a framework spelling change for a change in the underlying architecture.

## PostgreSQL + SQLAlchemy: persistent data without raw SQL everywhere

PostgreSQL is the database server: it stores rows durably and enforces database constraints. SQLAlchemy is the ORM (Object Relational Mapper): it lets Python classes and objects represent tables and rows.

In `models.py`, each class inheriting from `Base` maps to a table:

```text
models.User  <-->  users table
models.Post  <-->  posts table
```

Columns map to fields. `primary_key=True` makes `id` the unique row identity. `unique=True` on an email tells PostgreSQL that two accounts cannot share it. `server_default=text('now()')` asks the database—not Python—to generate the creation time.

`models.Base.metadata.create_all(bind=engine)` creates any mapped tables that do not yet exist. This is convenient while learning. In production, schema changes are normally managed by migrations (for example Alembic), because `create_all` will not safely evolve an existing table.

### The session lifecycle

`engine` knows how to connect to the database. `SessionLocal` is a factory. `get_db()` creates one session per request, yields it to FastAPI, then closes it in `finally`, even if the endpoint raises an error.

```text
request begins -> make Session -> endpoint queries/changes objects
               -> commit if data changed -> close Session -> request ends
```

Important session operations in your code:

- `db.query(Model).filter(...).first()`: request at most one matching row.
- `.all()`: retrieve all matching rows.
- `db.add(object)`: stage a new object for insertion.
- `db.commit()`: make staged changes permanent in PostgreSQL.
- `db.refresh(object)`: reload database-generated values, such as `id` and `created_at`, into the Python object.
- `query.update(...)`: issue an SQL update for matching rows.
- `query.delete(...)`: issue an SQL delete for matching rows.

The comments using `cursor.execute(...)` are your earlier direct-`psycopg2` approach. They are valuable: they reveal the SQL that an ORM is ultimately expressing. The live endpoints use SQLAlchemy so you work at the model level while still benefiting from parameterized queries.

## Passwords: prove a password, never store one

Registration receives a plaintext password over the request body. `utils.hash()` sends it through Passlib’s `CryptContext`, configured for bcrypt, before the user is saved.

```text
registration: plaintext password -> bcrypt hash -> database
login:        plaintext password + stored hash -> verify -> True/False
```

A hash is one-way: the server does **not** decrypt a password. During login, bcrypt runs the submitted password through the same kind of calculation and checks whether it matches the stored hash. That is why `utils.verify(user_credentials.password, user.password)` is correct.

Never return, log, or put passwords in a JWT. `UserOut` and `response_model` protect the response side; you must also treat logs and environment variables carefully.

## Authentication with JWT: what happens, precisely

Authentication answers **“who are you?”** Authorization answers **“are you allowed to do this?”** You have implemented basic authentication; all authenticated users can currently operate on all posts, so ownership authorization is a later step.

### 1. Login

`OAuth2PasswordRequestForm` is FastAPI’s standard parser for an OAuth2 password-style login request. Despite your app using email accounts, OAuth2 calls the field `username`; the code deliberately treats `user_credentials.username` as the email.

Postman must send `POST /login` as `x-www-form-urlencoded`, with:

```text
username: your@email.com
password: your-plaintext-password
```

The endpoint looks up the user, verifies the password hash, then calls:

```python
oauth2.create_access_token(data={"user_id": user.id})
```

### 2. Token creation

`create_access_token` copies the data, adds an expiration (`exp`) 30 minutes in the future, and signs it using `python-jose` with `HS256` and the secret key.

A JWT is three Base64URL-looking sections separated by dots:

```text
header.payload.signature
```

The payload contains claims like `user_id` and `exp`. It is **encoded, not encrypted**: someone holding the token can read its payload. The signature is what prevents them from silently changing it. The secret key lets your server create and verify that signature.

### 3. Protected request

For a post endpoint, send this header:

```text
Authorization: Bearer <access_token>
```

`OAuth2PasswordBearer(tokenUrl='login')` extracts the bearer token from that header. It does not log anyone in by itself; it is the extraction/security scheme that FastAPI also shows in `/docs`.

`get_current_user` calls `verify_access_token`, which decodes the JWT, verifies its signature and expiry, extracts `user_id`, then queries the database for that user. Its return value becomes `current_user` in the post endpoint. That dependency is why post routes reject requests with no token, an altered token, an expired token, or a token with no user id claim.

```text
POST /login -> verify password -> signed token
GET /posts -> Bearer token -> verify signature/expiry -> user id -> database user -> endpoint
```

Your token represents an authenticated identity, but it does not yet restrict a post to its creator. The natural next design is a `user_id` foreign key on `Post`, then checks such as “only the post owner may edit/delete it.”

## A complete practice sequence in Postman

1. Start the server from the project root: `uvicorn app.main:app --reload`.
2. Open `http://127.0.0.1:8000/docs` to see FastAPI’s generated interactive documentation.
3. `POST /users/` with JSON:

   ```json
   {"email": "learner@example.com", "password": "a-long-practice-password"}
   ```

4. `POST /login` using `x-www-form-urlencoded` fields named `username` and `password`. Copy `access_token` from the response.
5. In Postman, set Authorization type to **Bearer Token** and paste it (or manually add the `Authorization` header).
6. `POST /posts/` with JSON, then try the read/update/delete routes.
7. Remove or alter the token once. Seeing the `401` happen makes the dependency chain real.

## Things to notice in your current code

These are not failures; they are useful checkpoints as the course progresses.

- `main.py` still contains an older direct `psycopg2` connection loop and in-memory `my_posts` helper functions. Your active post routes use SQLAlchemy and PostgreSQL instead. Those earlier pieces are now learning history and are redundant at runtime.
- Database credentials and the JWT secret are currently written in source code. Before sharing this project or deploying it, move them to environment variables / a `.env` file, keep that file out of Git, and rotate any secret that was ever committed or shared.
- `get_current_user` returns a `User` or potentially `None` if the token references a deleted user. A later hardening step should reject that case with the same `401` credentials exception.
- Post endpoints authenticate users but do not record an author. Therefore any valid user can update or delete any post by id. This is authentication without resource ownership authorization.
- `user_id: int = Depends(...)` in `update_post` is only a misleading annotation: the dependency actually returns a `models.User`. Prefer a name/type such as `current_user` when you revisit it.
- `PUT` is conventionally a full replacement. Your `PostCreate` schema makes all post fields available, which matches that learning-stage use case. A future `PATCH` endpoint normally uses a separate schema with optional fields.

## The vocabulary, in plain English

- **API:** a contract that lets software communicate through requests and responses.
- **Endpoint:** one callable API operation, identified by a method and path.
- **REST-style API:** an API that organizes operations around resources such as users and posts, using standard HTTP meanings.
- **JSON:** a text data format used by API request and response bodies.
- **Router:** a module-level group of related endpoints.
- **ORM:** a layer that maps Python objects to database tables and rows.
- **Model (SQLAlchemy):** a class that describes stored database data.
- **Schema (Pydantic):** a class that describes accepted or returned API data.
- **Validation:** checking that incoming data has the expected type/shape before using it.
- **Serialization:** converting Python/ORM data into a JSON-safe response shape.
- **Dependency:** reusable work FastAPI performs and injects into an endpoint.
- **Session:** one unit of database interaction for a request.
- **Commit:** make database changes permanent.
- **Hash:** a one-way password representation, not encrypted recoverable text.
- **Authentication:** establishing identity.
- **Authorization:** deciding whether that identity may perform a specific action.
- **JWT:** a signed, compact token that carries claims such as a user id and expiration.
- **Bearer token:** a credential where possession is enough to use it; protect it like a temporary password.

## The recall checklist

When you forget how a backend feature works, ask these questions in order:

1. What exact HTTP request should the client make?
2. Which router function receives it?
3. What schema validates the input?
4. Which dependencies must succeed first (database, current user)?
5. What database model/query performs the lookup or change?
6. When is `commit()` necessary?
7. What response schema is safe to return?
8. Which status code tells the client what happened?

If you can trace those eight answers for one endpoint without looking, you understand it—not just its syntax.

## Your next conceptual milestone

The next big idea is not “more FastAPI syntax.” It is **ownership**: connect a post to its creator and turn “a valid user” into “the valid user who owns this resource.” That will combine every layer you have already learned: a foreign key/model change, schema choice, JWT-derived current user, query filters, and `403` authorization decisions.
