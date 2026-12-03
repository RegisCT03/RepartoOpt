"""
wsgi.py
Punto de entrada para servidores de producción (gunicorn, etc.)
    gunicorn wsgi:app
"""

from application import create_app

app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
