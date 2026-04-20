from django.urls import path
from . import views

app_name = "web"

urlpatterns = [
    path("", views.home_view, name="home"),
    path("users/", views.users_view, name="users"),
    path("users/<user_id>/recommendations/", views.user_recommendations_modal_view, name="user_recommendations_modal"),
    path("delete_user/<user_id>/", views.delete_user_view, name="delete_user"),
    path("manage_user_data/<user_id>/", views.manage_user_data, name="manage_user_data"),
    path("watch_movie/<user_id>/<movie_id>/", views.watch_movie_ajax_view, name="watch_movie_ajax"),

    # Ai related path
    path("train_model/", views.train_model, name="train_model"),
    path("train_model/start/", views.start_training_view, name="train_model_start"),
]
