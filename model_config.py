"""Central Ollama selection; no network access at import time."""
import os
import json
from pathlib import Path
from contextvars import ContextVar
from contextlib import contextmanager
from functools import wraps
from ollama import Client

DEFAULT_MODEL = "qwen3.5:9b"
CONFIG = Path(__file__).resolve().with_name("orgsim_model.json")
_active = ContextVar("orgsim_active_model", default=None)

def names(response):
    return sorted({m.model for m in (response.models or []) if m.model})

@contextmanager
def managed_client(timeout=5):
    """Close the Ollama HTTP client after each operation."""
    client = Client(timeout=timeout)

    try:
        yield client
    finally:
        close = getattr(client, "close", None)

        if callable(close):
            close()
        else:
            # Compatibility with Ollama Python 0.6.2
            transport = getattr(client, "_client", None)
            close = getattr(transport, "close", None)

            if callable(close):
                close()


def installed_models():
    with managed_client() as client:
        return names(client.list())

def preferences():
    if CONFIG.exists():
        return json.loads(CONFIG.read_text(encoding="utf-8"))
    return {"mode": "auto", "model": DEFAULT_MODEL}

def save_preferences(mode, model):
    if mode not in ("auto", "manual") or model not in installed_models():
        raise ValueError("Select an installed model.")
    temp = CONFIG.with_suffix(".tmp")
    temp.write_text(json.dumps({"mode": mode, "model": model}), encoding="utf-8")
    temp.replace(CONFIG)

def get_model():
    locked = _active.get()

    if locked:
        return locked

    with managed_client() as client:
        installed = names(client.list())
        pref = preferences()
        explicit = os.getenv("ORGSIM_MODEL")

        if explicit or pref.get("mode") == "manual":
            selected = explicit or pref.get("model")

            if selected not in installed:
                raise RuntimeError(
                    "Selected Ollama model is not installed: "
                    + str(selected)
                )

            return selected

        running = names(client.ps())

        if len(running) == 1 and running[0] in installed:
            return running[0]

        preferred = pref.get("model", DEFAULT_MODEL)

        if len(running) > 1:
            if preferred in running and preferred in installed:
                return preferred

            raise RuntimeError(
                "Multiple models loaded. "
                "Select one in Settings or set ORGSIM_MODEL."
            )

        if preferred in installed:
            return preferred

        if DEFAULT_MODEL in installed:
            return DEFAULT_MODEL

        if len(installed) == 1:
            return installed[0]

        raise RuntimeError(
            "No preferred model available. "
            "Select an installed model."
        )

@contextmanager
def model_scope(model=None):
    selected = _active.get() or model or get_model()
    token = _active.set(selected)
    try:
        yield selected
    finally:
        _active.reset(token)

def locked_workflow(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        with model_scope() as model:
            result = fn(*args, **kwargs)
            if isinstance(result, dict):
                result["model"] = model
            return result
    return wrapped

def display_model():
    try:
        return get_model()
    except Exception:
        return "Unavailable - check Settings / Ollama"

if __name__ == "__main__":
    print("Installed:", installed_models())
    print("Selected:", get_model())
