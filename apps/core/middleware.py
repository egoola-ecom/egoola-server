import logging
import time
import tracemalloc

logger = logging.getLogger("apps.request")


class RequestLoggingMiddleware:
    """One line per request to the `apps.request` logger: method, path,
    status, how long it took, and how much memory Django allocated
    answering it. First in `MIDDLEWARE` (see settings.py) so `get_response`
    below wraps the whole chain — every other middleware and the view
    itself — not just this app's own code.

    Memory is `tracemalloc`'s peak traced allocation since `reset_peak()`,
    not process RSS: RSS only grows and is shared across every request in
    flight, so it can't tell one request's cost from another's. tracemalloc
    does add some overhead to every allocation; that's the deliberate
    trade-off for a number that means something per request."""

    def __init__(self, get_response):
        self.get_response = get_response
        if not tracemalloc.is_tracing():
            tracemalloc.start()

    def __call__(self, request):
        tracemalloc.reset_peak()
        start = time.monotonic()
        response = self.get_response(request)
        duration_ms = (time.monotonic() - start) * 1000
        _, peak_bytes = tracemalloc.get_traced_memory()
        logger.info(
            "%s %s %s %.1fms %.1fKB",
            request.method,
            request.path,
            response.status_code,
            duration_ms,
            peak_bytes / 1024,
            extra={
                "method": request.method,
                "path": request.path,
                "status": response.status_code,
                "duration_ms": round(duration_ms, 1),
                "memory_kb": round(peak_bytes / 1024, 1),
            },
        )
        return response
