# app.py
from flask import Flask, render_template, request, redirect, url_for, session, jsonify
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from models import Base, User, Movie, Rating, Interest
from recommender import Recommender
import uuid
import os

DB = "sqlite:///recsys.db"
app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-secret-key")

engine = create_engine(DB, echo=False)
Base.metadata.create_all(engine)
SessionLocal = sessionmaker(bind=engine)

# recommender cache (rebuild after DB change)
rec = Recommender()

def get_or_create_user(db):
    sid = session.get("session_id")
    if not sid:
        sid = str(uuid.uuid4())
        session['session_id'] = sid
    user = db.query(User).filter_by(session_id=sid).first()
    if not user:
        user = User(session_id=sid)
        db.add(user)
        db.commit()
    return user

@app.route("/")
def index():
    db = SessionLocal()
    user = get_or_create_user(db)
    # show top 12 popular movies for onboarding
    popular = db.query(Movie).order_by(Movie.popularity.desc()).limit(12).all()
    return render_template("index.html", movies=popular)

@app.route("/onboard", methods=["POST"])
def onboard():
    # receive rating submissions from onboarding (JSON with movie_id -> rating)
    db = SessionLocal()
    user = get_or_create_user(db)
    data = request.json or {}
    for mid_str, rating in data.items():
        try:
            mid = int(mid_str)
            r = db.query(Rating).filter_by(user_id=user.id, movie_id=mid).first()
            if r:
                r.rating = float(rating)
            else:
                db.add(Rating(user_id=user.id, movie_id=mid, rating=float(rating)))
        except Exception:
            continue
    db.commit()
    rec.rebuild()
    return jsonify({"status":"ok"})

@app.route("/swipe")
def swipe_page():
    return render_template("swipe.html")

@app.route("/swipe/next")
def swipe_next():
    db = SessionLocal()
    user = get_or_create_user(db)
    # choose candidate movies: not rated nor interested
    rated = [r.movie_id for r in db.query(Rating).filter_by(user_id=user.id).all()]
    interested = [i.movie_id for i in db.query(Interest).filter_by(user_id=user.id).all()]
    excluded = set(rated + interested)
    # get recommendations (top 50)
    recs = rec.recommend_for_user(user.id, top_k=50)
    # pick first rec not excluded
    next_movie = None
    for item in recs:
        if item['id'] not in excluded:
            next_movie = item
            break
    if next_movie is None:
        # fallback: random popular movie not seen
        m = db.query(Movie).filter(~Movie.id.in_(excluded)).order_by(Movie.popularity.desc()).first()
        if not m:
            return jsonify({"done":True})
        next_movie = {"id": m.id, "title": m.title, "genres": m.genres, "poster_url": m.poster_url}
    else:
        m = db.query(Movie).get(next_movie['id'])
        next_movie['genres'] = m.genres
        next_movie['poster_url'] = m.poster_url
    return jsonify(next_movie)

@app.route("/swipe/action", methods=["POST"])
def swipe_action():
    db = SessionLocal()
    user = get_or_create_user(db)
    data = request.json
    mid = int(data.get("movie_id"))
    action = data.get("action")  # 'rate', 'interested', 'not_interested'
    if action == "rate":
        rating = float(data.get("rating", 0))
        r = db.query(Rating).filter_by(user_id=user.id, movie_id=mid).first()
        if r:
            r.rating = rating
        else:
            db.add(Rating(user_id=user.id, movie_id=mid, rating=rating))
        db.commit()
        rec.rebuild()
    elif action == "interested":
        # add interest/watchlist
        existing = db.query(Interest).filter_by(user_id=user.id, movie_id=mid).first()
        if not existing:
            db.add(Interest(user_id=user.id, movie_id=mid))
            db.commit()
        rec.rebuild()
    elif action == "not_interested":
        # optional: add small negative rating to avoid recommending immediately
        r = db.query(Rating).filter_by(user_id=user.id, movie_id=mid).first()
        if not r:
            db.add(Rating(user_id=user.id, movie_id=mid, rating=1.0))
            db.commit()
        rec.rebuild()
    return jsonify({"status":"ok"})

@app.route("/watchlist")
def watchlist():
    db = SessionLocal()
    user = get_or_create_user(db)
    items = db.query(Movie).join(Interest, Movie.id==Interest.movie_id).filter(Interest.user_id==user.id).all()
    return render_template("watchlist.html", movies=items)

@app.route("/ratings")
def ratings_page():
    db = SessionLocal()
    user = get_or_create_user(db)
    items = db.query(Movie, Rating).join(Rating, Movie.id==Rating.movie_id).filter(Rating.user_id==user.id).all()
    # items is list of tuples (Movie, Rating)
    return render_template("ratings.html", items=items)

@app.route("/recommendations")
def recommendations_page():
    db = SessionLocal()
    user = get_or_create_user(db)
    recs = rec.recommend_for_user(user.id, top_k=20)
    # fetch metadata for each recommended id
    movies = []
    for r in recs:
        m = db.query(Movie).get(r['id'])
        movies.append({"id": m.id, "title": m.title, "genres": m.genres, "score": r.get("score",0), "poster_url": m.poster_url})
    return render_template("recommendations.html", movies=movies)

if __name__ == "__main__":
    app.run(debug=True)
