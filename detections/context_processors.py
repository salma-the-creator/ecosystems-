import config


def engine_status(request):
    """Expose model / config state to every template (sidebar + top bar)."""
    configured = bool(config.ROBOFLOW_API_KEY) and "/" in (config.ROBOFLOW_MODEL_ID or "")
    return {
        "engine_model_id": config.ROBOFLOW_MODEL_ID or "not set",
        "engine_configured": configured,
    }
