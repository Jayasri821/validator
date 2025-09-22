from flask import Flask, request, jsonify, render_template
import pytesseract
from PIL import Image
import os
import fitz  # PyMuPDF for PDFs
import re
import hashlib

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'uploads'
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Path to Tesseract (update if installed elsewhere)
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

# ------------------ OCR Functions ------------------
def extract_text_from_image(file_path):
    img = Image.open(file_path)
    text = pytesseract.image_to_string(img)
    return text.strip()

def extract_text_from_pdf(file_path):
    text = ""
    doc = fitz.open(file_path)
    for page in doc:
        text += page.get_text()
    return text.strip()

# ------------------ Trust Score Logic ------------------
def calculate_trust_score(text):
    score = 0
    reasons = []

    # Check for student name markers
    if re.search(r"(Name|Student)", text, re.IGNORECASE):
        score += 20
        reasons.append("Contains student name")

    # Check for institution keywords
    if re.search(r"(University|College|Institute)", text, re.IGNORECASE):
        score += 20
        reasons.append("Contains institution name")

    # Check for degree/course keywords
    if re.search(r"(B\.?Tech|Degree|Certificate|Diploma|Graduation)", text, re.IGNORECASE):
        score += 20
        reasons.append("Contains degree/course details")

    # Check for year/date
    if re.search(r"20\d{2}", text):  # e.g., 2023, 2024
        score += 20
        reasons.append("Contains year/date")

    # Check for unique roll/ID patterns
    if re.search(r"[A-Z0-9]{6,}", text):  # e.g., REG12345
        score += 20
        reasons.append("Contains unique ID/roll number")

    return score, reasons

# ------------------ Hash Function ------------------
def compute_file_hash(file_path):
    sha256 = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            sha256.update(chunk)
    return sha256.hexdigest()

# ------------------ Routes ------------------
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload_file():
    if 'file' not in request.files:
        return jsonify({'error': 'No file uploaded'}), 400
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No selected file'}), 400

    filepath = os.path.join(app.config['UPLOAD_FOLDER'], file.filename)
    file.save(filepath)

    try:
        # Extract text depending on file type
        if file.filename.lower().endswith(('.png', '.jpg', '.jpeg', '.bmp')):
            text = extract_text_from_image(filepath)
        elif file.filename.lower().endswith('.pdf'):
            text = extract_text_from_pdf(filepath)
        else:
            return jsonify({'error': 'Unsupported file type'}), 400

        # Calculate trust score
        score, reasons = calculate_trust_score(text)

        # Compute SHA-256 hash
        file_hash = compute_file_hash(filepath)

        return jsonify({
            'ocr_text': text,
            'score': score,
            'reasons': reasons,
            'hash': file_hash
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ------------------ Run App ------------------
if __name__ == '__main__':
    app.run(debug=True)

