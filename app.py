import os
from flask import Flask, request, jsonify, send_file, render_template
from dotenv import load_dotenv
from extractor import extract_invoice_data, pdf_to_images
from excel_writer import build_excel

load_dotenv()

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 20 * 1024 * 1024  # 20 MB limit

ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "pdf"}


def allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/extract", methods=["POST"])
def extract():
    if "file" not in request.files:
        return jsonify({"error": "No file uploaded"}), 400

    file = request.files["file"]
    if not file.filename:
        return jsonify({"error": "Empty filename"}), 400
    if not allowed_file(file.filename):
        return jsonify({"error": "Unsupported file type. Please upload JPG, PNG, or PDF."}), 400

    file_bytes = file.read()
    filename = file.filename
    ext = filename.rsplit(".", 1)[1].lower()

    # Convert to list of image bytes
    if ext == "pdf":
        image_bytes_list = pdf_to_images(file_bytes)
        if not image_bytes_list:
            return jsonify({"error": "Could not read PDF pages"}), 400
    else:
        # For JPG/PNG, convert to PNG via PyMuPDF for consistency
        import fitz
        doc = fitz.open(stream=file_bytes, filetype=ext if ext != "jpg" else "jpeg")
        pix = doc[0].get_pixmap(matrix=fitz.Matrix(2.0, 2.0))
        image_bytes_list = [pix.tobytes("png")]
        doc.close()

    # Extract data with Claude
    data = extract_invoice_data(image_bytes_list)

    # Build Excel
    excel_buffer = build_excel(data, filename=filename)

    # Derive output filename
    base = filename.rsplit(".", 1)[0]
    output_name = f"{base}_extracted.xlsx"

    return send_file(
        excel_buffer,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        as_attachment=True,
        download_name=output_name,
    )


if __name__ == "__main__":
    if not os.getenv("ANTHROPIC_API_KEY"):
        print("WARNING: ANTHROPIC_API_KEY is not set. Copy .env.example to .env and add your key.")
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
