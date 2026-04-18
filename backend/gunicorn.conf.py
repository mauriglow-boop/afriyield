# Gunicorn configuration for production
import multiprocessing
import os

# Server socket
bind = "0.0.0.0:8000"
backlog = 2048

# Worker processes - (2 * CPU cores) + 1
workers = multiprocessing.cpu_count() * 2 + 1
worker_class = "sync"
worker_connections = 1000
timeout = 30
keepalive = 2

# Restart workers after this many requests
max_requests = 1000
max_requests_jitter = 50

# Logging
loglevel = os.getenv('LOG_LEVEL', 'info')
accesslog = "/home/app/logs/access.log"
errorlog = "/home/app/logs/error.log"
access_log_format = '%(h)s %(l)s %(u)s %(t)s "%(r)s" %(s)s %(b)s "%(f)s" "%(a)s" %(D)s'

# Process naming
proc_name = 'afriyield_backend'

# Server mechanics
daemon = False
pidfile = '/home/app/gunicorn.pid'
user = 'app'
group = 'app'
tmp_upload_dir = None

# SSL (if needed)
# keyfile = "/path/to/ssl/private.key"
# certfile = "/path/to/ssl/certificate.crt"

# Worker timeout
graceful_timeout = 30

# Preload application
preload_app = True

# Application
wsgi_module = 'config.wsgi'
callable = 'application'