# Finance Backend API

## 1. Project Overview

This project is a **REST API** for managing users, authentication, financial records, and aggregated dashboard metrics. It is built with:

| Layer | Technology |
|--------|------------|
| Web framework | **FastAPI** |
| Database | **SQLite** (`finance.db`, created alongside the process working directory) |
| ORM | **SQLAlchemy** (declarative models, session-per-request) |
| Password hashing | **passlib** with **bcrypt** |
| Authentication | **JWT** access tokens (**HS256**) via **python-jose** |
| Validation | **Pydantic** v2 schemas |

On startup, the app creates database tables from SQLAlchemy metadata (`Base.metadata.create_all`). Interactive documentation is available at `/docs` (Swagger UI) and `/redoc`.

---

## 2. Setup Instructions

### Prerequisites

- Python 3.10+ recommended (uses `list[...]` type hints)

### Create a virtual environment

**Windows (PowerShell):**

```powershell
cd path\to\finance-backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**macOS / Linux:**

```bash
cd path/to/finance-backend
python3 -m venv .venv
source .venv/bin/activate
```

### Install dependencies

```bash
pip install -r requirements.txt
```

### Run the application

From the **project root** (the directory that contains the `app` package):

```bash
uvicorn app.main:app --reload
```

The API listens on `http://127.0.0.1:8000` by default. Verify the service with `GET http://127.0.0.1:8000/`.

### Environment variables (production)

- **`SECRET_KEY`** — Used to sign JWTs. If unset, a development default is used; **set a strong secret in production**.

---

## 3. Design Decisions & Assumptions

- **SQLite** — Chosen for simplicity: no separate database server, single file (`finance.db`), and `connect_args={"check_same_thread": False}` so the engine works safely with FastAPI’s thread pool.
- **Table creation on import** — Tables are created at application load via `create_all`. There is no Alembic migration layer in this project; schema changes assume a compatible dev database or manual handling.
- **Registration and privilege escalation** — Public `POST /users/` always persists new users with role **`viewer`**, regardless of any `role` sent in the request body. This prevents clients from self-assigning `admin` or `analyst`.
- **JWT contents** — Tokens include `sub` (email) and `role`; protected routes resolve the user from the database after decoding the token.
- **Record ownership** — Create, list, update, and delete operations filter or scope by **`current_user.id`**. Even admins only see and mutate **their own** records in the records API; the API does not expose a cross-user records admin view.
- **Dashboard aggregation** — `GET /dashboard/summary` aggregates **all records in the database** (system-wide income, expense, net balance, and totals by category), not only the caller’s records. Access is still gated by authentication and role checks (all authenticated roles may call it).
- **bcrypt pin** — `requirements.txt` pins **`bcrypt==4.0.1`** for compatibility with **passlib**’s bcrypt backend.

---

## 4. API Structure

Routes are mounted **without a global `/api` prefix** unless you add one yourself.

### Root

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/` | Health-style message confirming the API is running |

### Authentication (`tags`: Authentication)

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| `POST` | `/login` | None | OAuth2-style form: `username` (email), `password`. Returns `access_token` and `token_type: bearer`. |

Use `Authorization: Bearer <access_token>` on protected routes. OpenAPI uses `tokenUrl` **`login`** (relative to the docs URL), matching `POST /login`.

### Users (`prefix`: `/users`)

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| `POST` | `/users/` | None | Register; new users are always stored as **viewer**. |
| `GET` | `/users/me` | Bearer | Current user profile (`UserResponse`). |
| `PUT` | `/users/{user_id}/role` | Bearer (**admin** only) | Body: `{ "new_role": "viewer" \| "analyst" \| "admin" }`. |

### Records (`prefix`: `/records`)

| Method | Path | Auth / RBAC | Description |
|--------|------|-------------|-------------|
| `GET` | `/records/` | **Admin** or **analyst** | List **current user’s** records (newest first). |
| `POST` | `/records/` | **Admin** only | Create a record owned by the current user. |
| `PUT` | `/records/{record_id}` | **Admin** only | Update a record **only if** it belongs to the current user. |
| `DELETE` | `/records/{record_id}` | **Admin** only | Delete a record **only if** it belongs to the current user. |

Request/response bodies use Pydantic schemas (e.g. amount must be strictly positive; `type` must be `income` or `expense` where enforced).

### Dashboard (`prefix`: `/dashboard`)

| Method | Path | Auth / RBAC | Description |
|--------|------|-------------|-------------|
| `GET` | `/dashboard/summary` | Any authenticated **admin**, **analyst**, or **viewer** | System-wide totals: income, expense, net balance, and per-category sums across **all** records. |

---

## 5. Default Roles & Permissions

| Role | Description | Typical capabilities in this API |
|------|-------------|--------------------------------|
| **admin** | Full operational control within the bounds below | Create/update/delete **own** records; list **own** records; change any user’s role via `PUT /users/{user_id}/role`; view **system-wide** dashboard summary; use `GET /users/me`. |
| **analyst** | Read-oriented elevated access to records | List **own** records; **system-wide** dashboard summary; `GET /users/me`. **Cannot** create/update/delete records or change roles. |
| **viewer** | Default for self-registration | `GET /users/me`; **system-wide** dashboard summary. **Cannot** access records CRUD endpoints or role management. |

**Permission summary**

- **403** — Authenticated but role not allowed for the route (`RoleChecker`: *Operation not permitted*).
- **401** — Missing/invalid token or unknown user.
- **404** — e.g. record not found or not owned by the user (for record mutations).

New accounts created through **`POST /users/`** are always **`viewer`** until an **admin** promotes them with **`PUT /users/{user_id}/role`**.

---

## 6. Production Readiness & Future Enhancements

While this backend is fully functional and includes production-grade features like JWT Authentication, strict Pydantic validation, and Role-Based Access Control, it is currently configured as a prototype for assessment purposes. 

If this were to be deployed to a true production environment, the following infrastructure steps would be taken:
- **Database Migration:** Swap the local SQLite database for a more robust, highly concurrent relational database like PostgreSQL.
- **Security Hardening:** Manage the `SECRET_KEY` and database credentials via a secure environment variable manager (e.g., AWS Secrets Manager).
- **Network Security:** Enforce strict HTTPS/TLS at the load-balancer or reverse-proxy level (e.g., Nginx or cloud provider).
- **Data Retention:** Implement automated daily database backups and point-in-time recovery.
