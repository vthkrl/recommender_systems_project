# load_data.py
import pandas as pd
from sqlalchemy import create_engine
from models import Base, Movie
import re
from sqlalchemy.orm import sessionmaker

DB = "sqlite:///recsys.db"

def extract_year(title):
    m = re.search(r'\((\d{4})\)', title)
    if m:
        return int(m.group(1))
    return None

def main():
    movies = pd.read_csv("movies.csv")  # movieId,title,genres
    engine = create_engine(DB, echo=False)
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()

    # optional ratings.csv for popularity
    try:
        ratings = pd.read_csv("ratings.csv")  # userId,movieId,rating,timestamp
        pop = ratings.groupby("movieId").rating.agg(["count","mean"]).reset_index().rename(columns={"count":"rating_count","mean":"rating_mean"})
    except Exception:
        pop = pd.DataFrame(columns=["movieId", "rating_count", "rating_mean"])

    for _, row in movies.iterrows():
        mid = int(row.movieId)
        title = row.title
        genres = row.genres if pd.notna(row.genres) else ""
        year = extract_year(title)
        # poster_url left blank — you can populate later
        p = pop[pop.movieId == mid]
        popularity = float(p.rating_count.values[0]) if len(p) else 0.0
        movie = Movie(id=mid, title=title, genres=genres, year=year, poster_url=None, popularity=popularity)
        session.merge(movie)

    session.commit()
    print("Loaded movies, DB: recsys.db")

if __name__ == "__main__":
    main()
