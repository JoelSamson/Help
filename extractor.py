import json
import os
import google.generativeai as genai

SYSTEM_PROMPT = """You are an invoice data extraction specialist.
Extract all data from the invoice image and return ONLY valid JSON with this exact structure:
{
  "vendor_name": "string or null",
  "vendor_address": "string or null",
  "invoice_number": "string or null",
  "invoice_date": "string or null",
  "due_date": "string or null",
  "bill_to_name": "string or null",
  "bill_to_address": "string or null",
  "line_items": [
    {
      "description": "string",
      "quantity": "string or null",
      "unit_price": "string or null",
      "total": "string or null"
    }
  ],
  "subtotal": "string or null",
  "tax_rate": "string or null",
  "tax_amount": "string or null",
  "discount": "string or null",
  "grand_total": "string or null",
  "currency": "string or null",
  "payment_terms": "string or null",
  "notes": "string or null"
}
If a field is not found in the invoice, use null. Do not include any text outside the JSON."""


def pdf_to_images(pdf_bytes: bytes) -> list[bytes]:
    """Convert each page of a PDF to PNG bytes."""
    import fitz  # PyMuPDF
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    images = []
    for page in doc:
        mat = fitz.Matrix(2.0, 2.0)  # 2x zoom for better quality
        pix = page.get_pixmap(matrix=mat)
        images.append(pix.tobytes("png"))
    doc.close()
    return images


def extract_invoice_data(image_bytes_list: list[bytes]) -> dict:
    """Send invoice images to Gemini and return structured JSON data."""
    genai.configure(api_key=os.environ["GEMINI_API_KEY"])
    model = genai.GenerativeModel("gemini-2.0-flash", system_instruction=SYSTEM_PROMPT)

    parts = []
    for i, img_bytes in enumerate(image_bytes_list):
        parts.append({"mime_type": "image/png", "data": img_bytes})
        if len(image_bytes_list) > 1:
            parts.append(f"(Page {i + 1} of {len(image_bytes_list)})")

    parts.append("Extract all invoice data from the image(s) above and return as JSON.")

    response = model.generate_content(parts)
    response_text = response.text

    # Strip markdown code fences if present
    text = response_text.strip()
    if text.startswith("```"):
        lines = text.split("\n")
        text = "\n".join(lines[1:-1]) if lines[-1].strip() == "```" else "\n".join(lines[1:])

    return json.loads(text)
