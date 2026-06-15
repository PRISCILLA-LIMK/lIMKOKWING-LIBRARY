# Limkokwing University Library Management Portal

A professional-grade, asynchronous RESTful API and visual front-end portal for managing university library resources (books, authors, and reviews). This application is built using **FastAPI**, **SQLAlchemy ORM**, **PostgreSQL**, and serves a modern glassmorphic web interface.

This project is licensed under the MIT open-source license and is aligned with **UN Sustainable Development Goal 4 (SDG 4): Quality Education**.

---

## Features
- **Stateless Authentication**: Protected routes secured via OAuth2 with JSON Web Tokens (JWT) and encrypted passwords (bcrypt).
- **Role-Based Access Control (RBAC)**: Distinguishes between **Administrators** (full CRUD controls over catalog resources) and **Students** (ability to browse the library and submit reviews).
- **Asynchronous Execution**: Native async/await implementation for database handling and non-blocking I/O tasks.
- **Dynamic Frontend**: A modern Single Page Application (SPA) with a dark theme, glassmorphic styles, responsive grid layout, and real-time catalog search.
- **Database Portability**: Runs on PostgreSQL, with automatic migration and an SQLite fallback for immediate testing.
- **Seed Data**: Pre-loads mock authors, books, reviews, and test accounts on first start.
- **Interactive Documentation**: Instant Swagger UI (`/docs`) and ReDoc (`/redoc`) configurations.

---

## Prerequisites
- **Python**: Version 3.10 or higher.
- **PostgreSQL** (Optional, falls back to SQLite automatically).

---

## Installation & Setup

### 1. Clone or Extract the Project
Ensure the project files are located in your workspace:
```
C:\Users\DELL\Desktop\OOP Ass\
```

### 2. Install Dependencies
Open your command terminal in the project directory and run:
```bash
pip install -r requirements.txt
```

### 3. Run the Server (SQLite Default Sandbox)
Start Uvicorn to run the application immediately:
```bash
uvicorn main:app --reload
```
You should see output indicating that the server is running:
`INFO: Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)`

Open `http://127.0.0.1:8000/` in your web browser to view the application!

---

## Database Configuration (Connecting to PostgreSQL & pgAdmin)

By default, the application runs on a local SQLite database (`library.db`). When you have pgAdmin and PostgreSQL configured, update the connection to point to Postgres:

1. Open **pgAdmin** and connect to your database server.
2. Right-click **Databases** -> **Create** -> **Database...**. Name it `limkokwing_db` and click Save.
3. Open the `.env` file in the project folder.
4. Uncomment the `DATABASE_URL` line for PostgreSQL and update it with your username and password:
   ```env
   DATABASE_URL=postgresql+asyncpg://<username>:<password>@localhost:5432/limkokwing_db
   ```
   *For example, if your PostgreSQL username is `postgres` and password is `admin123`:*
   ```env
   DATABASE_URL=postgresql+asyncpg://postgres:admin123@localhost:5432/limkokwing_db
   ```
5. Restart your Uvicorn server. FastAPI will automatically initialize the database schema and populate it with initial seed data.
6. Refresh pgAdmin, navigate to `Databases` -> `limkokwing_db` -> `Schemas` -> `public` -> `Tables`. You will see the newly created database tables!

---

## Accessing Endpoints & Testing

### 1. The Interactive Web Portal
Go to:
[http://127.0.0.1:8000/](http://127.0.0.1:8000/)

- Use the search bar in the side pane to filter books.
- Select a book to read its reviews, fetch recommended books, or write a review.
- Click **Login** and log in with one of our preloaded accounts to unlock credentials:

| Account Type | Username | Password | Privileges |
| :--- | :--- | :--- | :--- |
| **Administrator** | `admin` | `admin123` | Can Add, Edit, Delete Books/Authors, Delete Reviews |
| **Student** | `student` | `student123` | Can view books/authors, write reviews |

*Tip: You can also register a new user. Any registered username containing "admin" is automatically granted administrative access for evaluation convenience.*

### 2. Swagger UI (Auto Documentation)
Go to:
[http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

- This page shows all the REST endpoints.
- To test protected routes directly in Swagger:
  1. Click **Authorize** (top right).
  2. Enter `admin` and `admin123` as the username and password.
  3. Click **Authorize**. You can now test CRUD operations using the "Try it out" buttons.

### 3. ReDoc
Go to:
[http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc)
- Displays clean, read-only REST documentation.
