from django.contrib import messages
from django.db.models import OuterRef, Exists, Q
from django.http import JsonResponse
from django.shortcuts import redirect, get_object_or_404
from django.template.response import TemplateResponse
from django.views.decorators.http import require_POST

from web.ai import recommend_movies_for_user
from web.forms import UserForm
from web.models import User, Movie, UserWatchedMovie
from web.training_service import start_training_job, is_training_running
from web.training_state import get_state_snapshot


# Create your views here.
def home_view(request):
    return TemplateResponse(request, "main.html", {
        "movie_count": Movie.objects.count(),
        "user_count": User.objects.count(),
        "watched_count": UserWatchedMovie.objects.count(),
    })


def manage_user_data(request, user_id):
    # Logic to create user data

    movies = Movie.objects.annotate(
        is_watched=Exists(UserWatchedMovie.objects.filter(user_id=user_id, movie_id=OuterRef("pk")))
    ).order_by("-is_watched", "name").all()

    if request.GET.get('q'):
        query = request.GET['q']
        movies = movies.filter(Q(name__icontains=query) | Q(genre__icontains=query) | Q(casts__icontains=query), )

    movies = movies[:500]

    context = {
        "movies": movies,
        "user": User.objects.get(id=user_id),
    }

    return TemplateResponse(request, "manage_user_data.html", context)


def users_view(request):
    form = UserForm(request.POST or None)
    if request.method == "POST":
        if form.is_valid():
            form.save()
            messages.success(request, "User created successfully!")
        else:
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f"Error in {field}: {error}")

    context = {
        "form": form,
        "users": User.objects.all(),
    }

    return TemplateResponse(request, "users.html", context)


def user_recommendations_modal_view(request, user_id):
    user = get_object_or_404(User, id=user_id)

    limit = request.GET.get("limit", 10)
    try:
        limit = int(limit)
    except (TypeError, ValueError):
        limit = 10

    limit = max(1, min(limit, 30))

    recommendations = []
    error_message = None

    try:
        recommendations = recommend_movies_for_user(user=user, limit=limit)
    except ValueError as exc:
        error_message = str(exc)

    context = {
        "user": user,
        "recommendations": recommendations,
        "error_message": error_message,
    }
    return TemplateResponse(request, "partials/recommendations_modal_content.html", context)


def delete_user_view(request, user_id):
    try:
        user = User.objects.get(id=user_id)
        user.delete()
        messages.success(request, "User deleted successfully!")
    except User.DoesNotExist:
        messages.error(request, "User not found.")
    return redirect("web:users")


def watch_movie_ajax_view(request, user_id, movie_id):
    if request.method == "POST":
        try:
            user = User.objects.get(id=user_id)
            movie = Movie.objects.get(id=movie_id)
            UserWatchedMovie.objects.update_or_create(user=user, movie=movie)
            messages.success(request, f"Marked '{movie.name}' as watched!")
        except User.DoesNotExist:
            messages.error(request, "User not found.")
            return JsonResponse({"status": "success", "success": False})
        except Movie.DoesNotExist:
            messages.error(request, "Movie not found.")
            return JsonResponse({"status": "success", "success": False})
    return JsonResponse({"status": "success", "success": True})


def train_model(request):
    if request.method == "POST":
        started = start_training_job()
        if started:
            messages.success(request, "Treinamento iniciado em background.")
        else:
            messages.warning(request, "Um treinamento ja esta em execucao.")
        return redirect("web:train_model")

    context = {
        "training_state": get_state_snapshot(),
        "is_running": is_training_running(),
    }
    return TemplateResponse(request, "training_progress.html", context)


@require_POST
def start_training_view(request):
    started = start_training_job()
    if started:
        return JsonResponse({
            "success": True,
            "started": True,
            "message": "Treinamento iniciado.",
        })

    return JsonResponse({
        "success": True,
        "started": False,
        "message": "Ja existe um treinamento em execucao.",
    })


