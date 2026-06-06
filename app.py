from flask import Flask, request, jsonify, send_file, Response
from flask_cors import CORS
import yt_dlp
import os
import tempfile
import re
import threading
import uuid
import time

app = Flask(__name__)
CORS(app)  # Permite peticiones desde el frontend

# Almacena el progreso de descargas activas
download_progress = {}

# ─────────────────────────────────────────
# Utilidades
# ─────────────────────────────────────────

SUPPORTED_PLATFORMS = [
    r'twitter\.com', r'x\.com',
    r'instagram\.com',
    r'tiktok\.com',
    r'facebook\.com', r'fb\.watch'
]

def is_supported_url(url):
    return any(re.search(p, url, re.IGNORECASE) for p in SUPPORTED_PLATFORMS)

def quality_to_format(quality):
    formats = {
        '1080p': 'bestvideo[height<=1080][ext=mp4]+bestaudio[ext=m4a]/best[height<=1080][ext=mp4]/best[height<=1080]/best',
        '720p':  'bestvideo[height<=720][ext=mp4]+bestaudio[ext=m4a]/best[height<=720][ext=mp4]/best[height<=720]/best',
        '480p':  'bestvideo[height<=480][ext=mp4]+bestaudio[ext=m4a]/best[height<=480][ext=mp4]/best[height<=480]/best',
        'audio': 'bestaudio[ext=m4a]/bestaudio/best',
    }
    return formats.get(quality, formats['720p'])

# ─────────────────────────────────────────
# RUTA 1: Obtener info del video
# ─────────────────────────────────────────

@app.route('/api/info', methods=['POST'])
def get_video_info():
    data = request.get_json()
    url  = (data or {}).get('url', '').strip()

    if not url:
        return jsonify({'error': 'URL requerida'}), 400

    if not is_supported_url(url):
        return jsonify({'error': 'Plataforma no soportada'}), 400

    ydl_opts = {
        'quiet': True,
        'no_warnings': True,
        'extract_flat': False,
        'cookiesfrombrowser': None,
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)

        # Thumbnail: elige la mejor disponible
        thumbnail = info.get('thumbnail') or ''
        thumbnails = info.get('thumbnails', [])
        if thumbnails:
            best = max(thumbnails, key=lambda t: (t.get('width') or 0) * (t.get('height') or 0))
            thumbnail = best.get('url', thumbnail)

        return jsonify({
            'title':     info.get('title', 'Video sin título'),
            'duration':  info.get('duration'),          # segundos
            'uploader':  info.get('uploader') or info.get('channel', ''),
            'thumbnail': thumbnail,
            'platform':  info.get('extractor_key', ''),
            'view_count': info.get('view_count'),
            'like_count': info.get('like_count'),
        })

    except yt_dlp.utils.DownloadError as e:
        msg = str(e)
        if 'Private' in msg or 'private' in msg:
            return jsonify({'error': 'El video es privado o requiere login'}), 403
        if 'removed' in msg or 'unavailable' in msg.lower():
            return jsonify({'error': 'El video no está disponible'}), 404
        return jsonify({'error': f'No se pudo obtener la info: {msg[:120]}'}), 400
    except Exception as e:
        return jsonify({'error': f'Error inesperado: {str(e)[:120]}'}), 500


# ─────────────────────────────────────────
# RUTA 2: Descargar video (streaming directo)
# ─────────────────────────────────────────

@app.route('/api/download', methods=['POST'])
def download_video():
    data    = request.get_json()
    url     = (data or {}).get('url', '').strip()
    quality = (data or {}).get('quality', '720p')

    if not url or not is_supported_url(url):
        return jsonify({'error': 'URL inválida'}), 400

    tmp_dir  = tempfile.mkdtemp()
    out_tmpl = os.path.join(tmp_dir, '%(title)s.%(ext)s')
    fmt      = quality_to_format(quality)
    ext      = 'mp3' if quality == 'audio' else 'mp4'

    ydl_opts = {
        'format':  fmt,
        'outtmpl': out_tmpl,
        'quiet':   True,
        'no_warnings': True,
        'merge_output_format': ext,
        'postprocessors': [{
            'key': 'FFmpegVideoConvertor',
            'preferedformat': ext,
        }] if quality != 'audio' else [{
            'key': 'FFmpegExtractAudio',
            'preferredcodec': 'mp3',
            'preferredquality': '192',
        }],
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info     = ydl.extract_info(url, download=True)
            filename = ydl.prepare_filename(info)

        # Busca el archivo descargado (puede tener extensión diferente)
        actual_file = None
        for f in os.listdir(tmp_dir):
            full = os.path.join(tmp_dir, f)
            if os.path.isfile(full):
                actual_file = full
                break

        if not actual_file:
            return jsonify({'error': 'No se encontró el archivo descargado'}), 500

        safe_title = re.sub(r'[^\w\s\-]', '', info.get('title', 'video'))[:60]
        download_name = f"{safe_title}.{ext}"
        mime = 'audio/mpeg' if ext == 'mp3' else 'video/mp4'

        def cleanup_and_stream():
            with open(actual_file, 'rb') as f:
                while chunk := f.read(1024 * 64):
                    yield chunk
            # Limpia archivos temporales tras envío
            try:
                os.remove(actual_file)
                os.rmdir(tmp_dir)
            except Exception:
                pass

        return Response(
            cleanup_and_stream(),
            mimetype=mime,
            headers={
                'Content-Disposition': f'attachment; filename="{download_name}"',
                'Content-Length': str(os.path.getsize(actual_file)),
            }
        )

    except yt_dlp.utils.DownloadError as e:
        return jsonify({'error': f'Error de descarga: {str(e)[:120]}'}), 400
    except Exception as e:
        return jsonify({'error': f'Error: {str(e)[:120]}'}), 500


# ─────────────────────────────────────────
# RUTA 3: Health check
# ─────────────────────────────────────────

@app.route('/api/health', methods=['GET'])
def health():
    return jsonify({'status': 'ok', 'version': '1.0.0'})


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)
