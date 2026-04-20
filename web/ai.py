import tensorflow as tf
import numpy as np

from web.models import User, Movie, UserWatchedMovie

WEIGHTS = {
    "genre": 0.3,
    "rating": 0.2,
    "classification": 0.15,
    "casts": 0.15,
    "gender": 0.05,
    "year": 0.05,
    "age": 0.05,
    "state": 0.05,
}
CONTEXT = {}
MODEL = None


def flatten(l):
    return [i for s in l for i in s]


def normalize(value, min_value, max_value):
    if max_value == min_value:
        return 0.5
    return (value - min_value) / (max_value - min_value)


def one_hot_weighted(value, index_dict, weight):
    one_hot = [0] * len(index_dict)
    if value is not None and value.lower().strip() in index_dict:
        one_hot[index_dict[value.lower().strip()]] = weight
    return one_hot


def multi_hot_weighted(value_str, index_dict, weight):
    multi_hot = [0] * len(index_dict)
    if value_str is not None:
        for value in value_str.split(","):
            value = value.strip().lower()
            if value in index_dict:
                multi_hot[index_dict[value]] = weight
    return multi_hot


def make_index_from_comma_separated_string(input_list: list[str]):
    """ Convert a list of comma-separated strings to an index dictionary.
        Example:
            input_list = [
                "Action, Comedy",
                "Comedy, Drama",
                "Action, Drama",
            ]
            Output: {
                "action": 0,
                "comedy": 1,
                "drama": 2,
            }
    """
    splitted_list = [item.split(",") for item in input_list if item]
    splitted_list = flatten(splitted_list)
    splitted_list = sorted(set([item.strip().lower() for item in splitted_list if item.strip()]))
    index = {item: idx for idx, item in enumerate(splitted_list)}
    return index


def make_index_from_list(input_list: list[str]):
    """ Convert a list of strings to an index dictionary.
        Example:
            input_list = [
                "PG-13",
                "R",
                "PG-13",
            ]
            Output: {
                "pg-13": 0,
                "r": 1,
            }
    """
    unique_items = sorted(set([item.strip().lower() for item in input_list if item.strip()]))
    index = {item: idx for idx, item in enumerate(unique_items)}
    return index


def build_movie_state_profile(users: list[User], state_index: dict, state_weight: float):
    state_counts_per_movie = {}
    total_per_movie = {}

    for user in users:
        if not user.state:
            continue
        user_state = user.state.strip().lower()
        if user_state not in state_index:
            continue

        state_pos = state_index[user_state]

        for movie in user.watched_movies.all():
            if movie.id not in state_counts_per_movie:
                state_counts_per_movie[movie.id] = [0] * len(state_index)
                total_per_movie[movie.id] = 0

            state_counts_per_movie[movie.id][state_pos] += 1
            total_per_movie[movie.id] += 1

    movie_state_profile = {}
    for movie_id, counts in state_counts_per_movie.items():
        total = total_per_movie[movie_id] or 1
        movie_state_profile[movie_id] = [(c / total) * state_weight for c in counts]

    return movie_state_profile


def build_movie_gender_profile(users, gender_index, gender_weight):
    gender_counts_per_movie = {}
    total_per_movie = {}

    for user in users:
        user_gender = user.gender.strip().lower() if user.gender else None
        if user_gender not in gender_index:
            continue

        for movie in user.watched_movies.all():
            if movie.id not in gender_counts_per_movie:
                gender_counts_per_movie[movie.id] = [0] * len(gender_index)
                total_per_movie[movie.id] = 0

            gender_counts_per_movie[movie.id][gender_index[user_gender]] += 1
            total_per_movie[movie.id] += 1

    movie_gender_profile = {}
    for movie_id, counts in gender_counts_per_movie.items():
        total = total_per_movie[movie_id] or 1
        movie_gender_profile[movie_id] = [(c / total) * gender_weight for c in counts]

    return movie_gender_profile


def make_context(users: list[User], movies: list[Movie]):
    # User related features
    min_age = min([user.age for user in users])
    max_age = max([user.age for user in users])
    avg_age = sum([user.age for user in users]) / len(users)
    gender_index = {"male": 0, "female": 1}
    state_list = [user.state.lower().strip() for user in users if user.state]
    state_index = make_index_from_list(state_list)

    # Movie related features
    sum_age_per_movie = {}
    count_per_movie = {}
    for user in users:
        for movie in user.watched_movies.all():
            sum_age_per_movie[movie.id] = sum_age_per_movie.get(movie.id, 0) + user.age
            count_per_movie[movie.id] = count_per_movie.get(movie.id, 0) + 1

    movie_watched_avg_age = {}
    for movie_id in sum_age_per_movie:
        avg_age_for_movie = sum_age_per_movie[movie_id] / count_per_movie[movie_id]
        movie_watched_avg_age[movie_id] = normalize(avg_age_for_movie, min_age, max_age) * WEIGHTS["age"]

    movie_watched_state_profile = build_movie_state_profile(users, state_index, WEIGHTS["state"])
    movie_watched_gender_profile = build_movie_gender_profile(users, gender_index, WEIGHTS["gender"])

    # = Year
    min_year = min([movie.year for movie in movies])
    max_year = max([movie.year for movie in movies])
    avg_year = sum([movie.year for movie in movies]) / len(movies) if len(movies) > 0 else 0

    # = Rating
    min_rating = min([movie.rating for movie in movies])
    max_rating = max([movie.rating for movie in movies])
    avg_rating = sum([movie.rating for movie in movies]) / len(movies) if len(movies) > 0 else 0

    # = Genre
    genre_index = make_index_from_comma_separated_string([m.genre for m in movies])

    # = Casts
    cast_index = make_index_from_comma_separated_string([m.casts for m in movies])

    # = Classification
    classification_index = make_index_from_list([movie.classification for movie in movies if movie.classification])

    return {
        "users": users,
        "movies": movies,
        "min_age": min_age,
        "max_age": max_age,
        "avg_age": avg_age,
        "gender_index": gender_index,
        "state_index": state_index,
        "min_year": min_year,
        "max_year": max_year,
        "avg_year": avg_year,
        "min_rating": min_rating,
        "max_rating": max_rating,
        "avg_rating": avg_rating,
        "genre_index": genre_index,
        "cast_index": cast_index,
        "classification_index": classification_index,
        "movie_watched_avg_age": movie_watched_avg_age,
        "movie_watched_state_profile": movie_watched_state_profile,
        "movie_watched_gender_profile": movie_watched_gender_profile,
        "dimensions": 3 + len(genre_index) + len(cast_index) + len(classification_index) + len(state_index) + len(gender_index),  # year + rating + avg_age + genre + casts + classification + state + gender
    }


def encode_movie(movie):
    year_encoded = normalize(movie.year, CONTEXT["min_year"], CONTEXT["max_year"]) * WEIGHTS["year"]
    rating_encoded = normalize(movie.rating, CONTEXT["min_rating"], CONTEXT["max_rating"]) * WEIGHTS["rating"]
    avg_age_encoded = CONTEXT["movie_watched_avg_age"].get(movie.id, 0.5 * WEIGHTS["age"])  # Default to 0.5 * WEIGHTS["age"] if not found
    genre_encoded = multi_hot_weighted(movie.genre, CONTEXT["genre_index"], WEIGHTS["genre"])
    cast_encoded = multi_hot_weighted(movie.casts, CONTEXT["cast_index"], WEIGHTS["casts"])
    classification_encoded = one_hot_weighted(movie.classification, CONTEXT["classification_index"], WEIGHTS["classification"])
    state_profile_encoded = CONTEXT["movie_watched_state_profile"].get(movie.id, [0.0] * len(CONTEXT["state_index"]))
    gender_profile_encoded = CONTEXT["movie_watched_gender_profile"].get(movie.id, [0.0] * len(CONTEXT["gender_index"]))

    return [year_encoded, rating_encoded, avg_age_encoded] + genre_encoded + cast_encoded + classification_encoded + state_profile_encoded + gender_profile_encoded


def encode_user(user):
    def user_demographic_vector():
        year_encoded = 0.5 * WEIGHTS["year"]
        rating_encoded = 0.5 * WEIGHTS["rating"]
        avg_age_encoded = normalize(user.age, CONTEXT["min_age"], CONTEXT["max_age"]) * WEIGHTS["age"]
        genre_encoded = [0.0] * len(CONTEXT["genre_index"])
        cast_encoded = [0.0] * len(CONTEXT["cast_index"])
        classification_encoded = [0.0] * len(CONTEXT["classification_index"])
        user_state_index = CONTEXT["state_index"].get(user.state.strip().lower(), None) if user.state else None
        state_profile_encoded = [0.0] * len(CONTEXT["state_index"])
        if user_state_index is not None:
            state_profile_encoded[user_state_index] = 1 * WEIGHTS["state"]
        user_gender_index = CONTEXT["gender_index"].get(user.gender.strip().lower(), None) if user.gender else None
        gender_profile_encoded = [0.0] * len(CONTEXT["gender_index"])
        if user_gender_index is not None:
            gender_profile_encoded[user_gender_index] = 1 * WEIGHTS["gender"]
        return [year_encoded, rating_encoded, avg_age_encoded] + genre_encoded + cast_encoded + classification_encoded + state_profile_encoded + gender_profile_encoded

    user_watched_movies = list(user.watched_movies.select_related("movie").all())
    movies_watched_count = len(user_watched_movies)
    user_demographic_vec = user_demographic_vector()

    if movies_watched_count == 0:
        # Cold start - 0.5 acts as a neutral value for normalization
        return user_demographic_vec

    # For users with watched movies, we can average the vectors of those movies
    watched_movie_vectors = [encode_movie(watched.movie) for watched in user_watched_movies]
    avg_vector = [sum(x) / len(watched_movie_vectors) for x in zip(*watched_movie_vectors)]

    # Combine demographic vector with watched movies avg vector using formula:
    # α * avg_vector + (1 - α) * demographic_vector
    # where α is a weight (e.g., 0.7 for movies and 0.3 for demographics)

    # Finding alpha:
    k = 5  # Hyperparameter to control how quickly we shift from demographics to watched movies
    alpha = min(0.7, movies_watched_count / (movies_watched_count + k))  # As user watches more movies, we rely more on their watched history

    # Combine the vectors
    demographic_vector = user_demographic_vec
    combined_vector = [alpha * avg + (1 - alpha) * demo for avg, demo in zip(avg_vector, demographic_vector)]
    return combined_vector


def create_training_data():
    inputs = []
    labels = []

    # Ratio of positive to negative samples 1:3
    for user in CONTEXT["users"]:
        positive_movies = [u.movie for u in UserWatchedMovie.objects.filter(user=user).select_related("movie").all()]
        if not positive_movies:
            continue

        negative_movies = [movie for movie in CONTEXT["movies"] if movie not in positive_movies]
        sampled_negative_movies = negative_movies[: len(positive_movies) * 3]  # Sample negative movies to maintain a 1:3 ratio

        for movie in positive_movies:
            # Adding user and movie vectors (watched/positive) together to create the input for the model
            inputs.append(encode_user(user) + encode_movie(movie))
            labels.append([1])

        for movie in sampled_negative_movies:
            # Adding user and movie vectors (not watched/negative) together to create the input for the model
            inputs.append(encode_user(user) + encode_movie(movie))
            labels.append([0])

    # Converte para numpy no final
    X = np.asarray(inputs, dtype=np.float32)  # esperado: [N, D]
    y = np.asarray(labels, dtype=np.float32)  # esperado: [N, 1]

    # Sanidade mínima
    if X.ndim != 2:
        raise ValueError(f"X deve ser 2D [N, D], veio shape={X.shape}")
    if y.ndim != 2 or y.shape[1] != 1:
        raise ValueError(f"y deve ser 2D [N, 1], veio shape={y.shape}")

    input_dim = CONTEXT["dimensions"] * 2
    if X.shape[1] != input_dim:
        raise ValueError(f"Dimensão inválida: X.shape[1]={X.shape[1]} != input_dim={input_dim}")

    return {
        "xs": X,
        "ys": y,
        "input_dim": input_dim,
    }


def configure_neural_network(train_data, progress_callback=None):

    total_epochs = 100

    class TrainingLogger(tf.keras.callbacks.Callback):
        def __init__(self, callback=None):
            super().__init__()
            self.callback = callback

        def _emit(self, payload):
            if self.callback:
                self.callback(payload)

        def on_train_begin(self, logs=None):
            self._emit({
                "type": "status",
                "running": True,
                "stage": "training",
                "message": "Treinamento em andamento...",
                "total_epochs": total_epochs,
            })

        def on_epoch_end(self, epoch, logs=None):
            logs = logs or {}
            loss = float(logs.get("loss", 0.0))
            accuracy = float(logs.get("accuracy", 0.0))

            self._emit({
                "type": "epoch",
                "epoch": epoch + 1,
                "total_epochs": total_epochs,
                "loss": loss,
                "accuracy": accuracy,
                "message": f"Epoca {epoch + 1}/{total_epochs}",
            })

    model = tf.keras.Sequential([
        tf.keras.layers.Dense(128, activation='relu', input_shape=[train_data["input_dim"]]),
        tf.keras.layers.Dense(64, activation='relu'),
        tf.keras.layers.Dense(32, activation='relu'),
        tf.keras.layers.Dense(1, activation='sigmoid')
    ])
    model.compile(optimizer='adam', loss='binary_crossentropy', metrics=['accuracy'])

    print("Starting model training...")
    model.fit(train_data["xs"],
              train_data["ys"],
              epochs=total_epochs,
              batch_size=32,
              shuffle=True,
              callbacks=[
                  TrainingLogger(progress_callback)
              ])
    return model


def train_model(progress_callback=None):
    global CONTEXT, MODEL

    def emit(payload):
        if progress_callback:
            progress_callback(payload)

    emit({
        "type": "status",
        "running": True,
        "stage": "loading_data",
        "message": "Carregando dados para treinamento...",
    })

    users = list(User.objects.prefetch_related("watched_movies").all())
    movies = list(Movie.objects.all())

    if len(users) == 0 or len(movies) == 0:
        raise ValueError("Users and movies must exist in the database to train the model.")

    CONTEXT = make_context(users, movies)

    for movie in movies:
        movie.vector = encode_movie(movie)

    for user in users:
        user.vector = encode_user(user)

    if not all(len(movie.vector) == len(movies[0].vector) for movie in movies):
        raise ValueError("All movie vectors must have the same length.")

    if not all(len(user.vector) == len(users[0].vector) for user in users):
        raise ValueError("All user vectors must have the same length.")

    emit({
        "type": "status",
        "running": True,
        "stage": "preparing_data",
        "message": "Preparando dataset de treino...",
    })

    train_data = create_training_data()
    MODEL = configure_neural_network(train_data, progress_callback=progress_callback)
    return MODEL


def recommend_movies_for_user(user: User, limit: int = 10, include_watched: bool = False):
    """Return movie recommendations for a user ordered by predicted relevance.

    Parameters:
        user: User instance to recommend movies for.
        limit: Maximum number of recommendations.
        include_watched: If True, includes watched movies in candidates.
    """
    if user is None:
        raise ValueError("User cannot be None.")

    if limit <= 0:
        return []

    if MODEL is None:
        raise ValueError("Model is not trained yet. Call train_model() before requesting recommendations.")

    users = list(User.objects.prefetch_related("watched_movies").all())
    movies = list(Movie.objects.all())

    if len(users) == 0 or len(movies) == 0:
        return []

    # Keep encoding context aligned with the current database snapshot.
    global CONTEXT
    CONTEXT = make_context(users, movies)

    watched_movie_ids = set(UserWatchedMovie.objects.filter(user=user).values_list("movie_id", flat=True))

    candidate_movies = movies
    if not include_watched:
        candidate_movies = [movie for movie in movies if movie.id not in watched_movie_ids]

    if not candidate_movies:
        return []

    user_vector = encode_user(user)
    inputs = np.asarray([user_vector + encode_movie(movie) for movie in candidate_movies], dtype=np.float32)
    predictions = MODEL.predict(inputs, verbose=0).reshape(-1)

    scored_movies = list(zip(candidate_movies, predictions))
    scored_movies.sort(key=lambda item: float(item[1]), reverse=True)

    top_scored_movies = scored_movies[:limit]
    return [
        {
            "movie": movie,
            "score": float(score),
        }
        for movie, score in top_scored_movies
    ]
