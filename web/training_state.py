from copy import deepcopy
from datetime import datetime
import threading


_state_lock = threading.Lock()
_state = {
    "running": False,
    "stage": "idle",
    "message": "Aguardando inicio do treinamento.",
    "current_epoch": 0,
    "total_epochs": 0,
    "loss_history": [],
    "accuracy_history": [],
    "updated_at": None,
}


def reset_state():
    with _state_lock:
        _state["running"] = False
        _state["stage"] = "idle"
        _state["message"] = "Aguardando inicio do treinamento."
        _state["current_epoch"] = 0
        _state["total_epochs"] = 0
        _state["loss_history"] = []
        _state["accuracy_history"] = []
        _state["updated_at"] = datetime.utcnow().isoformat()


def update_state(payload: dict):
    event_type = payload.get("type", "status")
    with _state_lock:
        if event_type == "status":
            _state["running"] = payload.get("running", _state["running"])
            _state["stage"] = payload.get("stage", _state["stage"])
            _state["message"] = payload.get("message", _state["message"])
            _state["total_epochs"] = payload.get("total_epochs", _state["total_epochs"])

        elif event_type == "epoch":
            epoch = int(payload.get("epoch", 0))
            loss = float(payload.get("loss", 0.0))
            accuracy = float(payload.get("accuracy", 0.0))
            _state["running"] = True
            _state["stage"] = "training"
            _state["message"] = payload.get("message", "Treinando modelo...")
            _state["current_epoch"] = epoch
            _state["total_epochs"] = int(payload.get("total_epochs", _state["total_epochs"]))
            _state["loss_history"].append(loss)
            _state["accuracy_history"].append(accuracy)

        elif event_type == "completed":
            _state["running"] = False
            _state["stage"] = "completed"
            _state["message"] = payload.get("message", "Treinamento concluido.")

        elif event_type == "error":
            _state["running"] = False
            _state["stage"] = "error"
            _state["message"] = payload.get("message", "Erro durante o treinamento.")

        _state["updated_at"] = datetime.utcnow().isoformat()


def get_state_snapshot():
    with _state_lock:
        return deepcopy(_state)
