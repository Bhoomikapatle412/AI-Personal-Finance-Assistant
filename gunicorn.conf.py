import os


# One worker keeps the in-memory rate limiter consistent within an instance.
# Use shared Redis storage before scaling workers or service instances.
bind = f"0.0.0.0:{os.environ.get('PORT', '10000')}"
workers = 1
worker_class = "gthread"
threads = 4
timeout = 120
graceful_timeout = 30
keepalive = 5
accesslog = "-"
errorlog = "-"
capture_output = True
