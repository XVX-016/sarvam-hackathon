"""One retry for temporary Sarvam failures."""
import logging
import time

LOGGER = logging.getLogger(__name__)
TEMPORARY_STATUS = {429, 500, 502, 503, 504}

try:
    import httpx
    NETWORK_ERRORS = (httpx.TimeoutException, httpx.TransportError)
except ImportError:  # pragma: no cover - httpx ships with sarvamai
    NETWORK_ERRORS = ()


def is_temporary(error: Exception) -> bool:
    status = getattr(error, "status_code", None)
    if isinstance(status, int):
        return status in TEMPORARY_STATUS
    return isinstance(error, (TimeoutError, ConnectionError, *NETWORK_ERRORS))


def retry_once(operation, *, delay: float = 1.0):
    """Run an operation; retry it once if the failure looks temporary."""
    try:
        return operation()
    except Exception as error:
        if not is_temporary(error):
            raise
        LOGGER.warning("Temporary Sarvam failure (%s); retrying once", type(error).__name__)
        time.sleep(delay)
        return operation()
