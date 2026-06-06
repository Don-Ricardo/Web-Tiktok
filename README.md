# VidGrab 🎬

Descargador de videos HD para Twitter, Instagram, TikTok y Facebook.

## Archivos del proyecto

```
vidgrab/
├── app.py          ← Backend Flask (API REST)
├── serve.py        ← Servidor completo (API + frontend)
├── index.html      ← Frontend (interfaz web)
├── requirements.txt
├── Procfile        ← Para Render / Railway
└── README.md
```

---

## Opción A — Probar en local (tu computadora)

### 1. Instalar dependencias

```bash
# Crea un entorno virtual (recomendado)
python -m venv venv
source venv/bin/activate      # Mac/Linux
venv\Scripts\activate         # Windows

pip install -r requirements.txt
```

### 2. Instalar ffmpeg (necesario para unir video+audio)

- **Mac:**    `brew install ffmpeg`
- **Ubuntu:** `sudo apt install ffmpeg`
- **Windows:** Descarga desde https://ffmpeg.org/download.html y agrega al PATH

### 3. Iniciar el servidor

```bash
python serve.py
```

Abre en tu navegador: **http://localhost:5000**

---

## Opción B — Deploy gratis en Render.com

### Paso 1: Sube el código a GitHub

1. Crea un repo en https://github.com/new  (puede ser privado)
2. Sube todos los archivos:

```bash
git init
git add .
git commit -m "VidGrab inicial"
git remote add origin https://github.com/TU_USUARIO/vidgrab.git
git push -u origin main
```

### Paso 2: Crear Web Service en Render

1. Ve a https://render.com y crea cuenta gratis
2. Click en **New → Web Service**
3. Conecta tu repositorio de GitHub
4. Configura así:

| Campo | Valor |
|-------|-------|
| Name | vidgrab |
| Environment | Python 3 |
| Build Command | `pip install -r requirements.txt` |
| Start Command | `gunicorn serve:app --bind 0.0.0.0:$PORT --timeout 120 --workers 2` |
| Instance Type | Free |

5. Click **Create Web Service**

Render te dará una URL como: `https://vidgrab-xxxx.onrender.com`

> ⚠️ El plan gratuito de Render se "duerme" tras 15 min de inactividad.
> La primera petición puede tardar ~30 segundos en "despertar".

---

## Opción C — Deploy gratis en Railway.app

1. Ve a https://railway.app y crea cuenta con GitHub
2. **New Project → Deploy from GitHub repo**
3. Selecciona tu repositorio
4. Railway detecta el `Procfile` automáticamente
5. En **Variables** agrega: `PORT = 8080`
6. Click **Deploy**

Railway también ofrece $5 USD de crédito gratis al mes (suficiente para uso personal).

---

## Notas importantes

- **Instagram** puede requerir cookies si el video es de cuenta privada
- **Twitter/X** funciona mejor con videos públicos
- Los archivos se descargan en memoria temporal y se borran después
- `yt-dlp` se actualiza frecuentemente; si algo falla, corre: `pip install -U yt-dlp`
