import threading

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.db import close_old_connections

from web.ai import train_model
from web.training_state import reset_state, update_state


_training_lock = threading.Lock()
_training_thread = None


def _broadcast(payload: dict):
    update_state(payload)
    channel_layer = get_channel_layer()
    if channel_layer is not None:
        async_to_sync(channel_layer.group_send)(
            "training_progress",
            {
                "type": "training.message",
                "payload": payload,
            },
        )


def _run_training_job():
    close_old_connections()
    try:
        _broadcast({
            "type": "status",
            "running": True,
            "stage": "starting",
            "message": "Inicializando treinamento...",
        })
        train_model(progress_callback=_broadcast)
        _broadcast({
            "type": "completed",
            "message": "Treinamento concluido com sucesso.",
        })
    except Exception as exc:
        _broadcast({
            "type": "error",
            "message": f"Erro durante o treinamento: {exc}",
        })
    finally:
        close_old_connections()


def start_training_job() -> bool:
    global _training_thread

    with _training_lock:
        if _training_thread is not None and _training_thread.is_alive():
            return False

        reset_state()
        _training_thread = threading.Thread(
            target=_run_training_job,
            name="training-job-thread",
            daemon=True,
        )
        _training_thread.start()
        return True


def is_training_running() -> bool:
    with _training_lock:
        return _training_thread is not None and _training_thread.is_alive()
