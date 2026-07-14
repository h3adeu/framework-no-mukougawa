# プロセス管理に関する設定（Gunicorn の責務）
bind = "unix:/run/gunicorn/myproject.sock"
workers = 4
timeout = 30
graceful_timeout = 15
max_requests = 1000
max_requests_jitter = 50
accesslog = "/var/log/gunicorn/access.log"
errorlog = "/var/log/gunicorn/error.log"
worker_class = "uvicorn_worker.UvicornWorker"

# UvicornWorker 固有の設定
# uvicorn の loop, http, ws などは UvicornWorker の CONFIG_KWARGS で指定
