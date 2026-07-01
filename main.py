import os
import time
import jinja2
import praw
import datetime
import json
import wave

from dotenv import load_dotenv

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from moviepy import ImageClip, TextClip, VideoClip, concatenate_videoclips, AudioFileClip, concatenate_audioclips

# Importar Vosk
from vosk import Model, KaldiRecognizer

# Cargar variables de entorno (credenciales seguras)
load_dotenv()

# Función para calcular "hace ..." en el tiempo
def get_time_ago(created_utc):
    now = datetime.datetime.utcnow()
    created = datetime.datetime.utcfromtimestamp(created_utc)
    diff = now - created
    seconds = diff.total_seconds()
    minutes = seconds / 60
    hours = minutes / 60
    days = hours / 24
    if seconds < 60:
        return "justo ahora"
    elif minutes < 60:
        return f"hace {int(minutes)}min"
    elif hours < 24:
        return f"hace {int(hours)}h"
    else:
        return f"hace {int(days)}d"

# Configuración de Reddit (tus credenciales)
reddit = praw.Reddit(
    client_id=os.getenv("REDDIT_CLIENT_ID"),
    client_secret=os.getenv("REDDIT_CLIENT_SECRET"),
    user_agent=os.getenv("REDDIT_USER_AGENT")
)

# 1. Obtener datos de Reddit
# URL del post de Reddit
reddit_url = "https://www.reddit.com/r/Colombia/comments/1jkkglp/porque_los_colombianos_en_el_exterior_son_tan/"
submission = reddit.submission(url=reddit_url)

# Datos del post
question = submission.title
author = str(submission.author) if submission.author else "Desconocido"
subreddit_name = str(submission.subreddit.display_name)
time_ago = get_time_ago(submission.created_utc)

# Extraer el ícono del subreddit (por defecto si no existe)
subreddit_icon = submission.subreddit.icon_img
if not subreddit_icon:
    subreddit_icon = "https://www.redditstatic.com/avatars/defaults/v2/avatar_default_1.png"

# Obtener comentarios (almacenamos autor, cuerpo, fecha y avatar)
submission.comments.replace_more(limit=0)
all_comments = submission.comments.list()

answers = []
default_avatar = "https://www.redditstatic.com/avatars/avatar_default_02_24A0ED.png"
for comment in all_comments:
    if comment.body:
        avatar = default_avatar
        if comment.author and hasattr(comment.author, "icon_img") and comment.author.icon_img:
            avatar = comment.author.icon_img
        answers.append({
            "author": str(comment.author) if comment.author else "Desconocido",
            "body": comment.body,
            "time_ago": get_time_ago(comment.created_utc),
            "avatar": avatar
        })
answers = answers[:3]  # Ajusta la cantidad que necesites

# 2. Función para renderizar la plantilla HTML con Jinja2
def render_reddit_html(title, subreddit, author, time_ago, comments, show_post=True, subreddit_icon=""):
    template_loader = jinja2.FileSystemLoader(searchpath="./")
    template_env = jinja2.Environment(loader=template_loader)
    template = template_env.get_template("reddit_template.html")
    html_content = template.render(
        title=title,
        subreddit=subreddit,
        author=author,
        time_ago=time_ago,
        comments=comments,
        show_post=show_post,
        subreddit_icon=subreddit_icon,
    )
    return html_content

# 3. Función para crear screenshot con Selenium (headless)
from selenium.webdriver.common.by import By

def create_screenshot(html_content, output_image="reddit_post.png", element_selector=".post-container"):
    temp_html_path = "temp_reddit.html"
    with open(temp_html_path, "w", encoding="utf-8") as f:
        f.write(html_content)
    chrome_options = Options()
    chrome_options.add_argument("--headless")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    driver = webdriver.Chrome(options=chrome_options)
    driver.get("file://" + os.path.abspath(temp_html_path))
    
    # Espera para asegurar que el contenido se renderice
    time.sleep(2)
    
    # Localiza el elemento específico (puedes cambiar el selector si es necesario)
    element = driver.find_element(By.CSS_SELECTOR, element_selector)
    
    # Guarda la captura del elemento
    element_png = element.screenshot_as_png
    with open(output_image, "wb") as f:
        f.write(element_png)
    
    driver.quit()
    os.remove(temp_html_path)

# 4. Generar imágenes para pregunta y respuestas
screens = []

# (a) Captura de la pantalla de la pregunta (se muestra el post completo)
html_question = render_reddit_html(
    title=question,
    subreddit=subreddit_name,
    author=author,
    time_ago=time_ago,
    comments=[],
    show_post=True,
    subreddit_icon=subreddit_icon
)
question_img = "question.png"
create_screenshot(html_question, question_img)
screens.append(question_img)

# (b) Captura de cada respuesta por separado (sin mostrar la pregunta)
for i, ans in enumerate(answers, start=1):
    html_answer = render_reddit_html(
        title="",
        subreddit=subreddit_name,
        author="",
        time_ago="",
        comments=[ans],
        show_post=False
    )
    answer_img = f"answer_{i}.png"
    create_screenshot(html_answer, answer_img)
    screens.append(answer_img)

# 5. Función para detectar segmentos en el audio usando Vosk
def detect_segments(audio_path, keyword="sintetizar"):
    """
    Detecta los segmentos en el audio delimitados por la palabra clave.
    Retorna una lista de tuplas (inicio, fin) para cada segmento.
    """
    # Cargar el modelo de Vosk (asegúrate de tener el modelo en la carpeta "model")
    model = Model("model")
    
    wf = wave.open(audio_path, "rb")
    # Verificar que el audio es WAV mono con tasa de muestreo válida
    if wf.getnchannels() != 1 or wf.getsampwidth() != 2 or wf.getframerate() not in [8000, 16000, 44100]:
        raise Exception("El audio debe ser WAV mono con una tasa de muestreo de 8k, 16k o 44.1kHz")
    
    rec = KaldiRecognizer(model, wf.getframerate())
    rec.SetWords(True)
    
    segments = []
    current_segment_start = 0.0

    while True:
        data = wf.readframes(4000)
        if len(data) == 0:
            break
        if rec.AcceptWaveform(data):
            result = json.loads(rec.Result())
            if "result" in result:
                for word_info in result["result"]:
                    # Compara la palabra ignorando mayúsculas/minúsculas
                    if word_info["word"].lower() == keyword.lower():
                        # Se define el segmento hasta el inicio de la palabra clave
                        segments.append((current_segment_start, word_info["start"]))
                        # El siguiente segmento inicia al final de la palabra detectada
                        current_segment_start = word_info["end"]
    
    # Procesar el resultado final para incluir el último segmento
    final_result = json.loads(rec.FinalResult())
    if "result" in final_result and final_result["result"]:
        last_word = final_result["result"][-1]
        segments.append((current_segment_start, last_word["end"]))
    
    wf.close()
    return segments

# 6. Crear video con MoviePy sincronizando imágenes y audio
if __name__ == "__main__":
    audio_path = "complete_audio.wav"
    
    # Solo procesamos si el archivo de audio existe
    if os.path.exists(audio_path):
        segments = detect_segments(audio_path, keyword="sintetizar")
        print("Segmentos detectados (en segundos):")
        for start, end in segments:
            print(f"Desde {start:.2f} hasta {end:.2f} (duración: {end - start:.2f} seg)")

        # Validar que el número de segmentos coincide con el número de imágenes
        if len(segments) != len(screens):
            print("Advertencia: El número de segmentos detectados no coincide con el número de imágenes generadas.")
        else:
            # Cargar el audio completo con MoviePy
            full_audio = AudioFileClip(audio_path)

            clips = []
            audio_segments = []

            for img_path, (seg_start, seg_end) in zip(screens, segments):
                seg_duration = seg_end - seg_start
                clip = ImageClip(img_path).with_duration(seg_duration)
                clips.append(clip)
                
                segment_audio = full_audio.subclipped(seg_start, seg_end)
                audio_segments.append(segment_audio)

            final_audio = concatenate_audioclips(audio_segments)
            final_video = concatenate_videoclips(clips, method="compose")
            final_video = final_video.with_audio(final_audio)

            final_video.write_videofile("reddit_video.mp4", fps=24)
            print("Video final exportado correctamente a 'reddit_video.mp4'")
    else:
        print(f"El archivo de audio '{audio_path}' no fue encontrado. Asegúrate de generarlo primero.")
