# Reddit Video Generator

Script en Python para automatizar la creación de videos cortos (estilo TikTok, Shorts, Reels) a partir de hilos de Reddit.

El proyecto se encarga de extraer los datos mediante la API de Reddit, renderizar visualmente los comentarios usando plantillas HTML y Selenium, y finalmente ensamblar el video sincronizando las imágenes con una pista de audio local mediante MoviePy y la detección de voz offline (Vosk).

## Requisitos previos

- Python 3.9 o superior.
- Google Chrome instalado (Selenium usa el modo headless).
- [FFmpeg](https://ffmpeg.org/) configurado en las variables de entorno.
- Modelo de reconocimiento de voz de [Vosk](https://alphacephei.com/vosk/models) (descomprimir en una carpeta llamada `model/` en la raíz).

## Instalación y Configuración

1. Clona el repositorio y entra al directorio:
   ```bash
   git clone https://github.com/tu-usuario/reddit-video-generator.git
   cd reddit-video-generator
   ```

2. (Opcional) Crea y activa un entorno virtual:
   ```bash
   python -m venv venv
   # En Windows:
   venv\Scripts\activate
   # En macOS/Linux:
   source venv/bin/activate
   ```

3. Instala las dependencias:
   ```bash
   pip install -r requirements.txt
   ```

4. Crea un archivo `.env` en la raíz del proyecto basado en tus credenciales de la API de Reddit:
   ```env
   REDDIT_CLIENT_ID="tu_client_id"
   REDDIT_CLIENT_SECRET="tu_client_secret"
   REDDIT_USER_AGENT="tu_user_agent"
   ```

## Uso

1. Asegúrate de colocar tu archivo de audio base (`complete_audio.wav`) en la carpeta del proyecto. El script usa palabras clave en el audio para hacer los cortes.
2. Ejecuta el archivo principal:
   ```bash
   python main.py
   ```
3. Al finalizar, se generará un archivo `reddit_video.mp4` listo para publicar.

## Notas adicionales
- Los archivos generados temporalmente (`temp_reddit.html`, audios o recortes de imagen) son ignorados por Git para mantener el repositorio limpio.
- El diseño del post se puede modificar editando `reddit_template.html` y los iconos en `img/`.
