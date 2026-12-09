"""Bounded, process-local measurements of successful business API requests."""
from collections import deque
from math import ceil
from threading import Lock
from time import perf_counter


class ResponseMetrics:
    def __init__(self, limit=1000):
        self.limit = limit
        self.samples = deque(maxlen=limit)
        self.lock = Lock()

    def record(self, milliseconds):
        with self.lock:
            self.samples.append(milliseconds)

    def reset(self):
        with self.lock:
            self.samples.clear()

    def summary(self):
        with self.lock:
            values = sorted(self.samples)
        count = len(values)
        return {
            'sample_count': count,
            'sample_limit': self.limit,
            'average_ms': round(sum(values) / count, 3) if count else None,
            'p95_ms': round(values[ceil(count * .95) - 1], 3) if count else None,
        }


class ResponseTimeMiddleware:
    def __init__(self, app, metrics):
        self.app = app
        self.metrics = metrics

    async def __call__(self, scope, receive, send):
        path = scope.get('path', '')
        if (scope['type'] != 'http' or not path.startswith('/api/')
                or path.startswith('/api/auth/')
                or path.rstrip('/') == '/api/analytics/response-time'):
            await self.app(scope, receive, send)
            return
        start = perf_counter()
        status = 0

        async def measured_send(message):
            nonlocal status
            if message['type'] == 'http.response.start':
                status = message['status']
            if (message['type'] == 'http.response.body'
                    and not message.get('more_body', False)
                    and 200 <= status < 300):
                self.metrics.record((perf_counter() - start) * 1000)
            await send(message)

        await self.app(scope, receive, measured_send)
