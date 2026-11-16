import os
import secrets
import sys
import threading

if getattr(sys, 'frozen', False):
    app = None
else:
    from app import create_app
    app = create_app(os.getenv('APP_ENV', os.getenv('FLASK_ENV', 'development')))


if __name__ == '__main__':
    if getattr(sys, 'frozen', False):
        import ctypes
        import webview
        from werkzeug.serving import make_server
        from app import create_app
        from app.services.connection_service import active_database_url
        webview.settings['ALLOW_DOWNLOADS'] = True
        try:
            from app.config import config
            data_dir = config['local'].DATA_DIR
            os.makedirs(data_dir, exist_ok=True)
            secret_path = os.path.join(data_dir, 'secret.key')
            if os.path.exists(secret_path):
                with open(secret_path, encoding='utf-8') as secret_file:
                    secret_key = secret_file.read().strip()
            else:
                secret_key = secrets.token_hex(32)
                with open(secret_path, 'w', encoding='utf-8') as secret_file:
                    secret_file.write(secret_key)

            database_path = os.path.join(data_dir, 'vyaparbook.db')
            database_uri = f"sqlite:///{os.path.abspath(database_path).replace(os.sep, '/')}"
            shared_database_uri = active_database_url(data_dir)
            local_app = create_app('local', {
                'APP_ENV': 'local',
                'APP_MODE': 'local',
                'DATA_DIR': data_dir,
                'SECRET_KEY': secret_key,
                'SQLALCHEMY_DATABASE_URI': shared_database_uri or database_uri,
                'SESSION_COOKIE_SECURE': False,
            })
            server = make_server('127.0.0.1', 0, local_app, threaded=True)
            threading.Thread(target=server.serve_forever, daemon=True).start()
            webview.create_window(
                'Khata Desk',
                f'http://127.0.0.1:{server.server_port}/auth/login',
                width=1360,
                height=900,
                min_size=(1024, 720),
            )
            webview.start(gui='edgechromium', debug=False)
            server.shutdown()
            server.server_close()
        except Exception as error:
            ctypes.windll.user32.MessageBoxW(
                0,
                f'Khata Desk could not open its desktop window.\n\n{error}',
                'Khata Desk startup error',
                0x10,
            )
            sys.exit(1)
    else:
        app.run(host='127.0.0.1', port=5000, debug=True)
