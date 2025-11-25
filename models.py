# models.py
from sqlalchemy import Column, Integer, String, Float, Text, ForeignKey, DateTime, func, UniqueConstraint
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    session_id = Column(String(128), unique=True, nullable=False)

    ratings = relationship("Rating", back_populates="user")
    interests = relationship("Interest", back_populates="user")

class Movie(Base):
    __tablename__ = "movies"
    id = Column(Integer, primary_key=True)  # use movieId from dataset
    title = Column(String(300), nullable=False)
    genres = Column(String(300), nullable=True)
    year = Column(Integer, nullable=True)
    poster_url = Column(Text, nullable=True)
    popularity = Column(Float, default=0.0)  # computed from ratings counts/avg

    ratings = relationship("Rating", back_populates="movie")
    interests = relationship("Interest", back_populates="movie")

class Rating(Base):
    __tablename__ = "ratings"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    movie_id = Column(Integer, ForeignKey("movies.id"), nullable=False)
    rating = Column(Float, nullable=False)
    timestamp = Column(DateTime(timezone=True), server_default=func.now())

    user = relationship("User", back_populates="ratings")
    movie = relationship("Movie", back_populates="ratings")

    __table_args__ = (UniqueConstraint('user_id', 'movie_id', name='_user_movie_rating_uc'),)

class Interest(Base):
    __tablename__ = "interests"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    movie_id = Column(Integer, ForeignKey("movies.id"), nullable=False)
    timestamp = Column(DateTime(timezone=True), server_default=func.now())

    user = relationship("User", back_populates="interests")
    movie = relationship("Movie", back_populates="interests")

    __table_args__ = (UniqueConstraint('user_id', 'movie_id', name='_user_movie_interest_uc'),)
