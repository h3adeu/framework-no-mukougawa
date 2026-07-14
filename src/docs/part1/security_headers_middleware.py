class SecurityHeadersMiddleware:
    def __init__(self, app):
        self.app = app

    def __call__(self, environ, start_response):
        def custom_start_response(status, headers, exc_info=None):
            # セキュリティ関連のヘッダーを追加
            headers.append(("X-Content-Type-Options", "nosniff"))
            headers.append(("X-Frame-Options", "DENY"))
            headers.append(("X-XSS-Protection", "1; mode=block"))
            return start_response(status, headers, exc_info)

        return self.app(environ, custom_start_response)
