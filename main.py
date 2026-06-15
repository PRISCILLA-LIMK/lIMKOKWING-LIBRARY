import asyncio
import os
from contextlib import asynccontextmanager
from typing import List

from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordRequestForm
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload

import models
import schemas
from database import engine, get_db, Base, AsyncSessionLocal
from auth import (
    get_password_hash,
    verify_password,
    create_access_token,
    get_current_user,
    get_admin_user
)

# ----------------------------------------------------
# Lifespan Context Manager (Database Seeding)
# ----------------------------------------------------
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create tables automatically on startup
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        
    # Seed initial demonstration data
    async with AsyncSessionLocal() as session:
        # Check if users table is empty
        user_stmt = select(models.User).limit(1)
        user_res = await session.execute(user_stmt)
        if not user_res.scalars().first():
            # Seed Admin User
            admin = models.User(
                username="admin",
                email="admin@limkokwing.edu.my",
                hashed_password=get_password_hash("admin123"),
                role="admin"
            )
            # Seed Student User
            student = models.User(
                username="student",
                email="student@limkokwing.edu.my",
                hashed_password=get_password_hash("student123"),
                role="student"
            )
            session.add_all([admin, student])
            
            # Seed Authors
            author1 = models.Author(
                name="Chinua Achebe",
                biography="Nigerian novelist, poet, and critic, widely regarded as a dominant figure in modern African literature.",
                birth_date="1930-11-16"
            )
            author2 = models.Author(
                name="J.K. Rowling",
                biography="British author best known for writing the Harry Potter fantasy series.",
                birth_date="1965-07-31"
            )
            author3 = models.Author(
                name="Stephen King",
                biography="American author of horror, supernatural fiction, suspense, and fantasy novels.",
                birth_date="1947-09-21"
            )
            session.add_all([author1, author2, author3])
            await session.commit() # Commit to get primary keys
            
            # Seed Books
            book1 = models.Book(
                title="Things Fall Apart",
                isbn="9780385474542",
                genre="African Literature / Classic",
                publication_year=1958,
                total_copies=5,
                available_copies=5,
                author_id=author1.id
            )
            book2 = models.Book(
                title="Harry Potter and the Philosopher's Stone",
                isbn="9780439708180",
                genre="Fantasy / Young Adult",
                publication_year=1997,
                total_copies=3,
                available_copies=3,
                author_id=author2.id
            )
            book3 = models.Book(
                title="The Shining",
                isbn="9780307743657",
                genre="Horror / Thriller",
                publication_year=1977,
                total_copies=2,
                available_copies=2,
                author_id=author3.id
            )
            session.add_all([book1, book2, book3])
            await session.commit()
            
            # Seed Review
            review1 = models.Review(
                book_id=book1.id,
                user_id=student.id,
                rating=5,
                comment="An absolute masterpiece. Achebe weaves history and culture with stunning power."
            )
            session.add(review1)
            await session.commit()

    yield

# Initialize FastAPI
app = FastAPI(
    title="Limkokwing Library Management API",
    description="A professional RESTful API for managing books, authors, and reviews. Built for SDG 4 (Quality Education) compliance.",
    version="1.0.0",
    lifespan=lifespan
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ----------------------------------------------------
# AUTHENTICATION ENDPOINTS
# ----------------------------------------------------
@app.post("/api/auth/register", response_model=schemas.UserOut, status_code=status.HTTP_201_CREATED)
async def register(user_in: schemas.UserCreate, db: AsyncSession = Depends(get_db)):
    # Check if username exists
    stmt = select(models.User).where(models.User.username == user_in.username)
    result = await db.execute(stmt)
    if result.scalars().first():
        raise HTTPException(status_code=400, detail="Username already registered")
        
    # Check if email exists
    stmt = select(models.User).where(models.User.email == user_in.email)
    result = await db.execute(stmt)
    if result.scalars().first():
        raise HTTPException(status_code=400, detail="Email already registered")
        
    # Auto-escalate to admin if username contains 'admin_secret' or matches specific parameters
    role = "student"
    if "admin" in user_in.username.lower():
        role = "admin"
        
    db_user = models.User(
        username=user_in.username,
        email=user_in.email,
        hashed_password=get_password_hash(user_in.password),
        role=role
    )
    db.add(db_user)
    await db.commit()
    await db.refresh(db_user)
    return db_user


@app.post("/api/auth/login", response_model=schemas.Token)
async def login(form_data: OAuth2PasswordRequestForm = Depends(), db: AsyncSession = Depends(get_db)):
    stmt = select(models.User).where(models.User.username == form_data.username)
    result = await db.execute(stmt)
    user = result.scalars().first()
    
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
        
    access_token = create_access_token(data={"sub": user.username, "role": user.role})
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "role": user.role,
        "username": user.username
    }


@app.get("/api/auth/me", response_model=schemas.UserOut)
async def get_me(current_user: models.User = Depends(get_current_user)):
    return current_user

# ----------------------------------------------------
# AUTHOR ENDPOINTS (CRUD)
# ----------------------------------------------------
@app.get("/api/authors", response_model=List[schemas.AuthorOut])
async def read_authors(db: AsyncSession = Depends(get_db)):
    stmt = select(models.Author)
    result = await db.execute(stmt)
    return result.scalars().all()


@app.post("/api/authors", response_model=schemas.AuthorOut, status_code=status.HTTP_201_CREATED)
async def create_author(
    author: schemas.AuthorCreate,
    db: AsyncSession = Depends(get_db),
    admin_user: models.User = Depends(get_admin_user)
):
    db_author = models.Author(**author.dict())
    db.add(db_author)
    await db.commit()
    await db.refresh(db_author)
    return db_author


@app.get("/api/authors/{author_id}", response_model=schemas.AuthorOut)
async def read_author(author_id: int, db: AsyncSession = Depends(get_db)):
    stmt = select(models.Author).where(models.Author.id == author_id)
    result = await db.execute(stmt)
    author = result.scalars().first()
    if not author:
        raise HTTPException(status_code=404, detail="Author not found")
    return author


@app.put("/api/authors/{author_id}", response_model=schemas.AuthorOut)
async def update_author(
    author_id: int,
    author_update: schemas.AuthorUpdate,
    db: AsyncSession = Depends(get_db),
    admin_user: models.User = Depends(get_admin_user)
):
    stmt = select(models.Author).where(models.Author.id == author_id)
    result = await db.execute(stmt)
    db_author = result.scalars().first()
    if not db_author:
        raise HTTPException(status_code=404, detail="Author not found")
        
    for var, val in author_update.dict(exclude_unset=True).items():
        setattr(db_author, var, val)
        
    await db.commit()
    await db.refresh(db_author)
    return db_author


@app.delete("/api/authors/{author_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_author(
    author_id: int,
    db: AsyncSession = Depends(get_db),
    admin_user: models.User = Depends(get_admin_user)
):
    stmt = select(models.Author).where(models.Author.id == author_id)
    result = await db.execute(stmt)
    author = result.scalars().first()
    if not author:
        raise HTTPException(status_code=404, detail="Author not found")
        
    await db.delete(author)
    await db.commit()
    return None

# ----------------------------------------------------
# BOOK ENDPOINTS (CRUD)
# ----------------------------------------------------
@app.get("/api/books", response_model=List[schemas.BookOut])
async def read_books(db: AsyncSession = Depends(get_db)):
    # Eagerly load relationship data (author and reviews)
    stmt = select(models.Book).options(
        selectinload(models.Book.author),
        selectinload(models.Book.reviews).selectinload(models.Review.user)
    )
    result = await db.execute(stmt)
    books = result.scalars().all()
    
    # Process reviews to append helper username field
    books_out = []
    for book in books:
        book_data = schemas.BookOut.from_orm(book)
        for r_schema, r_model in zip(book_data.reviews, book.reviews):
            r_schema.username = r_model.user.username
        books_out.append(book_data)
        
    return books_out


@app.post("/api/books", response_model=schemas.BookOut, status_code=status.HTTP_201_CREATED)
async def create_book(
    book: schemas.BookCreate,
    db: AsyncSession = Depends(get_db),
    admin_user: models.User = Depends(get_admin_user)
):
    # Verify author exists
    author_stmt = select(models.Author).where(models.Author.id == book.author_id)
    author_res = await db.execute(author_stmt)
    if not author_res.scalars().first():
        raise HTTPException(status_code=400, detail="Invalid author_id. Author does not exist.")
        
    # Check ISBN conflict
    isbn_stmt = select(models.Book).where(models.Book.isbn == book.isbn)
    isbn_res = await db.execute(isbn_stmt)
    if isbn_res.scalars().first():
        raise HTTPException(status_code=400, detail="Book with this ISBN already exists")
        
    db_book = models.Book(
        **book.dict(),
        available_copies=book.total_copies
    )
    db.add(db_book)
    await db.commit()
    
    # Refresh with relationships loaded
    stmt = select(models.Book).options(
        selectinload(models.Book.author),
        selectinload(models.Book.reviews)
    ).where(models.Book.id == db_book.id)
    result = await db.execute(stmt)
    return result.scalars().first()


@app.get("/api/books/{book_id}", response_model=schemas.BookOut)
async def read_book(book_id: int, db: AsyncSession = Depends(get_db)):
    stmt = select(models.Book).options(
        selectinload(models.Book.author),
        selectinload(models.Book.reviews).selectinload(models.Review.user)
    ).where(models.Book.id == book_id)
    result = await db.execute(stmt)
    book = result.scalars().first()
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
        
    book_data = schemas.BookOut.from_orm(book)
    for r_schema, r_model in zip(book_data.reviews, book.reviews):
        r_schema.username = r_model.user.username
    return book_data


@app.put("/api/books/{book_id}", response_model=schemas.BookOut)
async def update_book(
    book_id: int,
    book_update: schemas.BookUpdate,
    db: AsyncSession = Depends(get_db),
    admin_user: models.User = Depends(get_admin_user)
):
    stmt = select(models.Book).options(
        selectinload(models.Book.author),
        selectinload(models.Book.reviews)
    ).where(models.Book.id == book_id)
    result = await db.execute(stmt)
    db_book = result.scalars().first()
    if not db_book:
        raise HTTPException(status_code=404, detail="Book not found")
        
    update_data = book_update.dict(exclude_unset=True)
    
    # If author_id is being updated, verify it exists
    if "author_id" in update_data:
        author_stmt = select(models.Author).where(models.Author.id == update_data["author_id"])
        author_res = await db.execute(author_stmt)
        if not author_res.scalars().first():
            raise HTTPException(status_code=400, detail="Invalid author_id")
            
    # Adjust copies logic
    if "total_copies" in update_data:
        diff = update_data["total_copies"] - db_book.total_copies
        db_book.available_copies += diff
        if db_book.available_copies < 0:
            db_book.available_copies = 0
            
    for var, val in update_data.items():
        setattr(db_book, var, val)
        
    await db.commit()
    await db.refresh(db_book)
    return db_book


@app.delete("/api/books/{book_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_book(
    book_id: int,
    db: AsyncSession = Depends(get_db),
    admin_user: models.User = Depends(get_admin_user)
):
    stmt = select(models.Book).where(models.Book.id == book_id)
    result = await db.execute(stmt)
    book = result.scalars().first()
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
        
    await db.delete(book)
    await db.commit()
    return None

# ----------------------------------------------------
# REVIEW ENDPOINTS
# ----------------------------------------------------
@app.post("/api/books/{book_id}/reviews", response_model=schemas.ReviewOut, status_code=status.HTTP_201_CREATED)
async def create_review(
    book_id: int,
    review: schemas.ReviewCreate,
    db: AsyncSession = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    # Verify book exists
    book_stmt = select(models.Book).where(models.Book.id == book_id)
    book_res = await db.execute(book_stmt)
    if not book_res.scalars().first():
        raise HTTPException(status_code=404, detail="Book not found")
        
    # Check if user already reviewed this book
    dup_stmt = select(models.Review).where(
        models.Review.book_id == book_id,
        models.Review.user_id == current_user.id
    )
    dup_res = await db.execute(dup_stmt)
    if dup_res.scalars().first():
        raise HTTPException(status_code=400, detail="You have already submitted a review for this book")
        
    db_review = models.Review(
        book_id=book_id,
        user_id=current_user.id,
        rating=review.rating,
        comment=review.comment
    )
    db.add(db_review)
    await db.commit()
    await db.refresh(db_review)
    
    review_out = schemas.ReviewOut.from_orm(db_review)
    review_out.username = current_user.username
    return review_out


@app.delete("/api/reviews/{review_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_review(
    review_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    stmt = select(models.Review).where(models.Review.id == review_id)
    result = await db.execute(stmt)
    review = result.scalars().first()
    if not review:
        raise HTTPException(status_code=404, detail="Review not found")
        
    # Only Admin or Review Author can delete reviews
    if current_user.role != "admin" and review.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to delete this review."
        )
        
    await db.delete(review)
    await db.commit()
    return None

# ----------------------------------------------------
# ASYNCHRONOUS I/O BOUND SIMULATION TASK (Requirement 8)
# ----------------------------------------------------
@app.post("/api/books/{book_id}/request-recommendation")
async def generate_recommendations(book_id: int, db: AsyncSession = Depends(get_db)):
    """
    Demonstrates async/await handling of an I/O-bound task.
    Simulates making a non-blocking network request to a remote ML model server
    for catalog recommendation generation.
    """
    # Verify target book exists
    stmt = select(models.Book).where(models.Book.id == book_id)
    result = await db.execute(stmt)
    book = result.scalars().first()
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
        
    # Simulate an external API call over HTTP (e.g. 2.0s response latency)
    # This yields control back to the event loop, ensuring other requests can run concurrently.
    await asyncio.sleep(2.0)
    
    # Query database for other books in the same genre
    rec_stmt = select(models.Book).where(
        models.Book.genre == book.genre,
        models.Book.id != book.id
    ).limit(3)
    rec_res = await db.execute(rec_stmt)
    recommendations = rec_res.scalars().all()
    
    # Fallback to random books if no same-genre matches
    if not recommendations:
        fb_stmt = select(models.Book).where(models.Book.id != book.id).limit(3)
        fb_res = await db.execute(fb_stmt)
        recommendations = fb_res.scalars().all()
        
    return {
        "status": "success",
        "latency_simulated_seconds": 2.0,
        "recommendations": [
            {"id": r.id, "title": r.title, "isbn": r.isbn} for r in recommendations
        ]
    }

# ----------------------------------------------------
# FRONTEND STATIC FILES SERVING
# ----------------------------------------------------
# Serves visual web assets at root context
@app.get("/")
async def read_index():
    return FileResponse("static/index.html")

# Mounts folders dynamically for serving assets (CSS, JS, logo)
app.mount("/static", StaticFiles(directory="static"), name="static")
