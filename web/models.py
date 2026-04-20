from django.db import models

# Create your models here.


class User(models.Model):
    name = models.CharField(max_length=100)
    age = models.IntegerField()
    gender = models.CharField(max_length=10)
    state = models.CharField(max_length=100)

    def __str__(self):
        return self.name


class Movie(models.Model):
    image_url = models.URLField()
    rank = models.IntegerField()
    name = models.CharField(max_length=200)
    year = models.IntegerField()
    rating = models.FloatField()
    genre = models.CharField(max_length=200)
    classification = models.CharField(max_length=50)
    run_time = models.CharField(max_length=20)
    tagline = models.CharField(max_length=512)
    budget = models.FloatField()
    box_office = models.FloatField()
    casts = models.CharField(max_length=512)
    directors = models.CharField(max_length=512)
    writers = models.CharField(max_length=512)

    def __str__(self):
        return self.title


class UserWatchedMovie(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="watched_movies")
    movie = models.ForeignKey(Movie, on_delete=models.CASCADE, related_name="watched_by_users")

    def __str__(self):
        return f"{self.user.name} watched {self.movie.name} with rating {self.rating}"