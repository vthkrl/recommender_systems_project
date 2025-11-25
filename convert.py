
import pandas as pd

# Convert u.data → ratings.csv
ratings = pd.read_csv("ml-100k/u.data", sep="\t", header=None,
                      names=["userId", "movieId", "rating", "timestamp"])
ratings.to_csv("ratings.csv", index=False)

# Convert u.item → movies.csv
movies = pd.read_csv("ml-100k/u.item", sep="|", header=None, encoding="latin-1",
                     names=["movieId", "title", "release_date", "video_release_date",
                            "imdb_url"] + [f"genre_{i}" for i in range(19)])
movies.to_csv("movies.csv", index=False)
