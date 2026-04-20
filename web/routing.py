from django.urls import path

from web.consumers import TrainingProgressConsumer


websocket_urlpatterns = [
    path("ws/train/progress/", TrainingProgressConsumer.as_asgi()),
]
