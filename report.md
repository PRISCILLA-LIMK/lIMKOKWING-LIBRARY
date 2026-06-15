# Project Report: Limkokwing Library Management API
**Academic Project Report on Design Choices, Sustainable Development Alignment, and Implementation Architecture**

---

## 1. Project Overview & Objectives
The goal of this project is to design, implement, and document a secure, scalable, and professional-grade REST API utilizing **FastAPI** as the primary framework, integrated with **SQLAlchemy ORM** and **PostgreSQL**. The project aligns with digital public goods compliance standards and industry practices.

To demonstrate a fully functional ecosystem, a modern **Single Page Application (SPA)** frontend is developed and served directly from the backend, providing users with an interactive, responsive dashboard to perform CRUD actions on library resources, write reviews, and request automated recommendations.

---

## 2. Alignment with UN Sustainable Development Goals (SDG 4)
The application is specifically aligned with **Sustainable Development Goal 4 (SDG 4): Quality Education**, which aims to "ensure inclusive and equitable quality education and promote lifelong learning opportunities for all."

The **Limkokwing Library Management API** supports this goal by:
- **Democratizing Knowledge Access**: Facilitating remote access to book indexes, structural metadata, and peer evaluations, allowing students to discover and utilize academic resources from any device.
- **Peer-to-Peer Collaborative Learning**: Including a star-rating and comment review system where students review texts, share academic feedback, and recommend books to peers, fostering a collaborative learning environment.
- **Resource Efficiency**: Digitizing search structures and indexing systems reduces print dependencies and decreases resource management waste in institutions.
- **Inclusion and Lifelong Learning**: Aligning with Open-Source licensing (MIT) guarantees that the software qualifies as a Digital Public Good, allowing other educational institutions to duplicate, extend, and adapt the platform for their local student communities.

---

## 3. Technology Stack & Architecture
The application employs a layered, asynchronous architecture to ensure horizontal scaling, performance, and clear separation of concerns.

### 3.1 Backend Core
- **FastAPI**: Chosen for its high execution speed, automatic Pydantic validation, native support for asynchronous programming, and automatic generation of documentation (Swagger UI and ReDoc).
- **SQLAlchemy 2.0 ORM**: Utilized with type-annotated definitions (`Mapped`, `mapped_column`) to provide strict type safety and object-relational mapping.
- **Asynchronous Drivers**:
  - `asyncpg` for production-level PostgreSQL async operations.
  - `aiosqlite` for light, file-based SQLite database fallback during local sandbox testing.

### 3.2 Security and Validation
- **JSON Web Tokens (JWT)**: Used for stateless authentication. Access tokens encode the username, role, and expiration timestamp.
- **Password Cryptography**: Cryptographic password hashing is implemented using `passlib` with the `bcrypt` algorithm.
- **Role-Based Access Control (RBAC)**: Custom FastAPI dependency injection filters requests based on the user's role:
  - **Student**: Read-only access to books and authors, read/write access to reviews.
  - **Admin**: Full read/write CRUD access to books and authors, ability to purge any reviews.

### 3.3 Frontend System
- **Single Page Application (SPA)**: Avoids complex bundle builds and serves assets statically directly from the FastAPI server (`/static`), resolving Cross-Origin Resource Sharing (CORS) complexities.
- **Visual System**: Styled with CSS Variables, modern Google Fonts ('Outfit' and 'Inter'), glassmorphic visual sheets (translucent backing, blur filters, narrow borders), and micro-animations to enhance user engagement.

---

## 4. RESTful API Design & Database Schema
The endpoints strictly follow RESTful conventions using predictable resources, plural nouns, and correct HTTP verbs.

### 4.1 Schema Entities (Database Relations)
```mermaid
erDiagram
    USERS ||--o{ REVIEWS : writes
    BOOKS ||--o{ REVIEWS : receives
    AUTHORS ||--o{ BOOKS : publishes
    
    USERS {
        int id PK
        string username UNIQUE
        string email UNIQUE
        string hashed_password
        string role
        datetime created_at
    }
    
    AUTHORS {
        int id PK
        string name
        string biography
        string birth_date
    }
    
    BOOKS {
        int id PK
        string title
        string isbn UNIQUE
        string genre
        int publication_year
        int total_copies
        int available_copies
        int author_id FK
    }
    
    REVIEWS {
        int id PK
        int book_id FK
        int user_id FK
        int rating
        string comment
        datetime created_at
    }
```

### 4.2 Endpoint Manifest
- **Auth Endpoint Block** (`/api/auth`):
  - `POST /register`: Registers new users (auto-assigns admin role if username includes "admin").
  - `POST /login`: Standard OAuth2 Login endpoint, returns JWT.
  - `GET /me`: Returns details of active authenticated user.
- **Author Endpoint Block** (`/api/authors`):
  - `GET /`: Lists all authors.
  - `POST /`: Creates an author (Admin Required).
  - `PUT /{id}`: Modifies an author (Admin Required).
  - `DELETE /{id}`: Deletes an author (Admin Required).
- **Book Endpoint Block** (`/api/books`):
  - `GET /`: Lists all books with embedded author details and reviewer comments.
  - `POST /`: Creates a book (Admin Required).
  - `PUT /{id}`: Modifies a book (Admin Required).
  - `DELETE /{id}`: Deletes a book (Admin Required).
  - `POST /{id}/request-recommendation`: Executes the asynchronous ML recommendation task.
- **Review Endpoint Block** (`/api/reviews`):
  - `POST /api/books/{book_id}/reviews`: Submits a rating (1-5) and comment (Authenticated Required).
  - `DELETE /api/reviews/{id}`: Purges a review (Author or Admin Required).

---

## 5. Asynchronous Programming Details
To satisfy the asynchronous requirement, all endpoints are declared with `async def` and utilize SQLAlchemy's async connection engine. 

Furthermore, an **asynchronous I/O-bound simulation** endpoint is provided at `/api/books/{book_id}/request-recommendation`. This endpoint simulates fetching personalized recommendation predictions from an external machine learning service. 
By utilizing:
```python
await asyncio.sleep(2.0)
```
the endpoint yields control back to the ASGI Uvicorn event loop during the simulated network latency. This allows the server to process other HTTP requests concurrently without blocking Uvicorn's main thread.

---

## 6. Database and pgAdmin Integration
The application uses environment variables to configure its database connection. The `.env` file contains:
```env
DATABASE_URL=sqlite+aiosqlite:///./library.db
```
During local testing, Uvicorn will fallback to SQLite automatically. 

### 6.1 Connecting to PostgreSQL and pgAdmin
When you are ready to connect to PostgreSQL:
1. **Create the Database**: Open pgAdmin, connect to your local PostgreSQL server, right-click **Databases** -> **Create** -> **Database...**, and name it `limkokwing_db`.
2. **Update Configuration**: In `.env`, uncomment and configure the PostgreSQL connection string:
   ```env
   DATABASE_URL=postgresql+asyncpg://<username>:<password>@localhost:5432/limkokwing_db
   ```
   *(e.g., `postgresql+asyncpg://postgres:admin123@localhost:5432/limkokwing_db`)*
3. **Start the Application**: Run the Uvicorn server. FastAPI's lifespan method will automatically connect, execute schema scripts, and seed initial tables inside your new PostgreSQL database.
4. **Verify in pgAdmin**: Expand your database tree: `Databases` -> `limkokwing_db` -> `Schemas` -> `public` -> `Tables`. You will see `users`, `authors`, `books`, and `reviews` tables generated and populated automatically.

---

## 7. Development Challenges & Solutions
1. **Asynchronous Lazy Loading Errors**: Under standard SQLAlchemy, relationship attributes are lazy-loaded. In async contexts, accessing un-loaded relationships causes errors.
   - *Solution*: Utilized SQLAlchemy's `selectinload` loading strategy inside queries (e.g., loading book authors and reviews concurrently during index fetch) to load dependent models before session yields.
2. **Cross-Origin Resource Sharing (CORS)**: Developing independent front-end apps usually requires configuring CORS middleware to prevent web browsers from blocking requests.
   - *Solution*: Mounted the front-end folder directly into the Uvicorn host under the static route, rendering the SPA at the root `/` URL, ensuring the API and UI are served from the same origin.
3. **Database Portability**: Swapping database connections between SQLite and PostgreSQL can break schemas or require driver changes.
   - *Solution*: Developed a URL parser in `database.py` that dynamically translates traditional connection strings into async-compatible formats (`postgresql+asyncpg` or `sqlite+aiosqlite`), allowing seamless environment-level switches.
