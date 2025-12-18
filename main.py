from flask import Flask, render_template, request, redirect, url_for, send_from_directory
from werkzeug.utils import secure_filename
from PIL import Image
import pytesseract
from gtts import gTTS
from deep_translator import GoogleTranslator
import os

UPLOAD_FOLDER = 'static/uploads/'
AUDIO_FOLDER = 'static/audio/'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['AUDIO_FOLDER'] = AUDIO_FOLDER

#pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


@app.route('/', methods=['GET'])
def index():
    # Serve the initial login page only
    return render_template('index.html')


@app.route('/login', methods=['POST'])
def login():
    # Simple login handler (no auth yet) — redirect to the upload page
    return redirect(url_for('old_index'))


@app.route('/old_index', methods=['GET', 'POST'])
def old_index():
    # Upload page and processing (moved from `/`)
    if request.method == 'POST':
        output_lang = request.form.get('output_lang')

        if 'file' not in request.files:
            return redirect(request.url)

        file = request.files['file']

        # Defensive filename handling
        fname = getattr(file, 'filename', '') or ''
        if not fname:
            return redirect(request.url)

        if file and allowed_file(fname):
            filename = secure_filename(fname)
            # ensure upload dir exists
            os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
            file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(file_path)

            return redirect(url_for('result', filename=filename, lang=output_lang))

    return render_template('old_index.html')


@app.route('/result/<filename>')
def result(filename):
    target_lang = request.args.get("lang", "en")

    # Ensure file exists
    image_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    if not os.path.exists(image_path):
        return "File not found", 404

    # OCR — Extract text
    text = pytesseract.image_to_string(Image.open(image_path))

    # Translate text
    translated_text = GoogleTranslator(source='auto', target=target_lang).translate(text)

    # Convert translated text to speech
    audio_filename = f"{os.path.splitext(filename)[0]}_{target_lang}.mp3"
    audio_path = os.path.join(app.config['AUDIO_FOLDER'], audio_filename)

    tts = gTTS(translated_text, lang=target_lang)
    tts.save(audio_path)

    return render_template(
        'result.html',
        image_path=url_for('static', filename=f'uploads/{filename}'),
        original_text=text,
        translated_text=translated_text,
        audio_filename=audio_filename,
        output_lang=target_lang
    )


@app.route('/audio/<filename>')
def serve_audio(filename):
    return send_from_directory(app.config['AUDIO_FOLDER'], filename)


if __name__ == '__main__':
    app.run(debug=True)

