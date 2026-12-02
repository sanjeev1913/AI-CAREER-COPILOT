import json
import os

import docx
import PyPDF2
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

ALLOWED_EXTENSIONS = (".pdf", ".docx", ".jpg", ".jpeg", ".png")
IMAGE_MIME_TYPES = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
}
GEMINI_MODEL = os.getenv("GEMINI_MODEL") or "gemini-3.8-flash"
FALLBACK_MODELS = ("gemini-3.8-flash", "gemini-3.5-flash-lite", "gemini-3.1-flash-lite")


def _get_client() -> genai.Client:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("GEMINI_API_KEY is not set in .env.")
    return genai.Client(api_key=api_key)


def _generate_content(client: genai.Client, contents, config: types.GenerateContentConfig):
    """Call Gemini with automatic fallback if the primary model is unavailable/overloaded."""
    candidates = [GEMINI_MODEL] + [m for m in FALLBACK_MODELS if m != GEMINI_MODEL]
    last_exc = None
    for model_name in candidates:
        try:
            return client.models.generate_content(
                model=model_name,
                contents=contents,
                config=config,
            )
        except Exception as exc:
            msg = str(exc)
            if any(code in msg for code in ("503", "429", "404", "UNAVAILABLE", "NOT_FOUND")):
                last_exc = exc
                continue
            raise
    raise last_exc


def _normalize_string_list(value) -> list[str]:
    if not isinstance(value, list):
        return []
    return [str(item).strip() for item in value if str(item).strip()]


def extract_text_from_image(image_bytes: bytes, mime_type: str) -> str:
    """Use Gemini Vision to extract text from an image."""
    client = _get_client()
    response = _generate_content(
        client,
        contents=[
            types.Part.from_bytes(data=image_bytes, mime_type=mime_type),
            (
                "Extract all readable text from this document image verbatim, "
                "preserving structure and bullet points. Return only the extracted text."
            ),
        ],
        config=types.GenerateContentConfig(
            system_instruction="You are a precise OCR assistant. Return only extracted text.",
            temperature=0,
        ),
    )
    return (response.text or "").strip()


def extract_text_from_file(file_storage) -> tuple[str | None, str | None]:
    """Extract text from uploaded PDF, DOCX, or image file.

    Returns (text, error_message).
    """
    if not file_storage or not file_storage.filename:
        return None, None

    filename = file_storage.filename.lower().strip()
    ext = os.path.splitext(filename)[1]

    if ext not in ALLOWED_EXTENSIONS:
        return None, "Unsupported file format. Please upload PDF, DOCX, JPG, JPEG, or PNG."

    try:
        file_storage.stream.seek(0)

        if ext == ".pdf":
            reader = PyPDF2.PdfReader(file_storage.stream)
            pages = [(page.extract_text() or "").strip() for page in reader.pages]
            text = "\n".join(p for p in pages if p).strip()
            if not text:
                return None, "No readable text found in PDF. If scanned, upload an image (PNG/JPG)."
            return text, None

        if ext == ".docx":
            document = docx.Document(file_storage.stream)
            parts = [para.text.strip() for para in document.paragraphs if para.text.strip()]
            for table in document.tables:
                for row in table.rows:
                    row_text = " | ".join(
                        cell.text.strip() for cell in row.cells if cell.text.strip()
                    )
                    if row_text:
                        parts.append(row_text)
            text = "\n".join(parts).strip()
            if not text:
                return None, "No readable text found in DOCX file."
            return text, None

        image_bytes = file_storage.read()
        if not image_bytes:
            return None, "Uploaded image file is empty."
        mime_type = IMAGE_MIME_TYPES[ext]
        text = extract_text_from_image(image_bytes, mime_type)
        if not text:
            return None, "Could not extract readable text from the image."
        return text, None

    except Exception as exc:
        return None, f"File extraction error ({ext}): {str(exc)}"


def analyze_resume(resume_text: str, jd_text: str) -> dict:
    """Compare a resume against a job description and return strict structured JSON."""
    prompt = f"""
You are a senior technical recruiter and hiring manager evaluating a candidate's resume against a specific Job Description.

Compare the Resume directly to the Job Description and produce an honest, specific evaluation.

STRICT OUTPUT RULES:
- Return ONLY a valid JSON object matching this exact schema:
{{
    "match_score": 0,
    "rejection_reasons": [],
    "missing_keywords": [],
    "required_changes": [],
    "interview_questions": []
}}
- "match_score": integer from 0 to 100 reflecting true fit against the JD requirements.
- "rejection_reasons": concrete reasons an ATS or hiring manager would reject this resume for THIS JD.
- "missing_keywords": exact skills, tools, frameworks, certifications, or domain terms from the JD missing in the resume.
- "required_changes": specific, actionable edits the candidate should make to their resume for this JD.
- "interview_questions": targeted technical and behavioral interview questions probing the candidate's gaps and JD requirements.

Job Description:
{jd_text}

Resume:
{resume_text}
"""
    try:
        client = _get_client()
        response = _generate_content(
            client,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction="You are a strict hiring manager and ATS evaluator. Output valid JSON only.",
                temperature=0.2,
                response_mime_type="application/json",
            ),
        )

        content = (response.text or "").strip()
        try:
            parsed = json.loads(content)
        except json.JSONDecodeError:
            start = content.find("{")
            end = content.rfind("}") + 1
            if start == -1 or end <= start:
                raise ValueError("Model response did not contain valid JSON.")
            parsed = json.loads(content[start:end])

        raw_score = parsed.get("match_score", 0)
        try:
            score = max(0, min(100, int(round(float(raw_score)))))
        except (TypeError, ValueError):
            score = 0

        return {
            "match_score": score,
            "rejection_reasons": _normalize_string_list(parsed.get("rejection_reasons")),
            "missing_keywords": _normalize_string_list(parsed.get("missing_keywords")),
            "required_changes": _normalize_string_list(parsed.get("required_changes")),
            "interview_questions": _normalize_string_list(parsed.get("interview_questions")),
        }

    except Exception as exc:
        return {
            "match_score": 0,
            "rejection_reasons": [],
            "missing_keywords": [],
            "required_changes": [],
            "interview_questions": [],
            "error": str(exc),
        }
