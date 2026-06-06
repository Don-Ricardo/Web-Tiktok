"""
Versión de app.py que también sirve el frontend (index.html).
Úsala en producción: el mismo servidor sirve la web y la API.
"""
from app import app
from flask import send_from_directory
import os

@app.route('/', defaults={'path': ''})
@app.route('/<path:path>')
def frontend(path):
    base = os.path.dirname(os.path.abspath(__file__))
    if path and os.path.exists(os.path.join(base, path)):
        return send_from_directory(base, path)
    return send_from_directory(base, 'index.html')

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)
