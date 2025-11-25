# recommender.py
import numpy as np
import pandas as pd
from sqlalchemy import create_engine
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.feature_extraction.text import CountVectorizer

DB = "sqlite:///recsys.db"

class Recommender:
    def __init__(self):
        self.engine = create_engine(DB, echo=False)
        self._build_cache()

    def _build_cache(self):
        # load ratings and movies
        ratings = pd.read_sql("SELECT user_id, movie_id, rating FROM ratings", self.engine)
        movies = pd.read_sql("SELECT id, title, genres, popularity FROM movies", self.engine).set_index("id")
        self.movies = movies
        if ratings.empty:
            self.user_item = pd.DataFrame()
            self.item_sim = pd.DataFrame()
        else:
            pivot = ratings.pivot_table(index='user_id', columns='movie_id', values='rating').fillna(0)
            self.user_item = pivot
            # item-based similarity
            item_matrix = pivot.T.values  # items x users
            self.item_ids = pivot.columns.tolist()
            if item_matrix.shape[0] > 1:
                sim = cosine_similarity(item_matrix)
                self.item_sim = pd.DataFrame(sim, index=self.item_ids, columns=self.item_ids)
            else:
                self.item_sim = pd.DataFrame()

        # content features from genres
        cv = CountVectorizer(token_pattern=r'[^|]+')
        genres = movies.fillna("").genres
        self.genre_vec = cv.fit_transform(genres)
        self.genre_df = pd.DataFrame(self.genre_vec.toarray(), index=movies.index, columns=cv.get_feature_names_out())

        # popularity normalized
        pop = movies.popularity.fillna(0)
        if pop.max() > 0:
            self.pop_norm = (pop - pop.min()) / (pop.max() - pop.min())
        else:
            self.pop_norm = pop

    def recommend_for_user(self, user_id, top_k=20, alpha=0.6, beta=0.2):
        """
        Hybrid:
         score = alpha * item_cf_score + (1-alpha-beta) * content_score + beta * popularity
        """
        # if no ratings exist at all -> return top popular
        if self.user_item.empty:
            top = self.movies.sort_values("popularity", ascending=False).head(top_k)
            return top.reset_index()[["id","title"]].to_dict('records')

        # get user's rated items and vector
        if user_id in self.user_item.index:
            user_ratings = self.user_item.loc[user_id]
        else:
            user_ratings = pd.Series(0, index=self.user_item.columns)

        # ITEM-CF score: weighted sum of similarities to items user rated positively
        liked_mask = user_ratings > 3.5  # threshold for "liked"
        if liked_mask.sum() == 0:
            # fallback: use any rated items by taking mean-centered ratings
            if (user_ratings != 0).sum() == 0:
                item_cf_score = pd.Series(0, index=self.user_item.columns)
            else:
                rated = user_ratings[user_ratings != 0]
                item_cf_score = self.item_sim.loc[rated.index].T.dot((rated - rated.mean()))
                item_cf_score = item_cf_score.reindex(self.user_item.columns).fillna(0)
        else:
            liked_items = user_ratings[liked_mask].index
            sim_to_likes = self.item_sim.loc[liked_items].mean(axis=0)
            item_cf_score = sim_to_likes.reindex(self.user_item.columns).fillna(0)

        # CONTENT score: build user genre preference vector
        user_seen = user_ratings[user_ratings != 0].index
        if len(user_seen):
            user_genre_pref = self.genre_df.loc[user_seen].multiply(user_ratings[user_seen], axis=0).sum()
        else:
            user_genre_pref = pd.Series(0, index=self.genre_df.columns)

        content_score = self.genre_df.dot(user_genre_pref)
        if content_score.max() != content_score.min():
            content_score = (content_score - content_score.min()) / (content_score.max() - content_score.min())
        else:
            content_score = content_score * 0

        # popularity
        popularity = self.pop_norm.reindex(self.movies.index).fillna(0)

        # align indexes
        item_cf_score = item_cf_score.reindex(self.movies.index).fillna(0)

        # final score - exclude already rated and interested items externally (filtering happens in app)
        score = alpha * item_cf_score + (1 - alpha - beta) * content_score + beta * popularity
        top = score.sort_values(ascending=False).head(top_k)
        results = [{"id": int(mid), "title": self.movies.loc[mid].title, "score": float(score.loc[mid])} for mid in top.index]
        return results

    def rebuild(self):
        self._build_cache()
