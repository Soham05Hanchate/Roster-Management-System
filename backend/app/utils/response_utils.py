"""Response envelope helpers."""


def success_response(data, message: str = "ok") -> dict:
    return {"data": data, "message": message}
