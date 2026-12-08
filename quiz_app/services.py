import yt_dlp
import whisper
from google import genai
import json
import re

def download_audio(url: str, tmp_filename: str) -> None:
    """Download the best available audio from a video to the given path."""
    ydl_opts = {
        "format": "bestaudio/best",
        "outtmpl": tmp_filename,
        "quiet": True,
        "noplaylist": True,
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        ydl.download([url])


def transcribe_audio(audio_path: str) -> str:
    """Transcribe a local audio file with Whisper and return the text."""
    model = whisper.load_model("turbo")
    result = model.transcribe(audio_path)
    return result["text"]


QUIZ_PROMPT = """
Based on the following transcript, generate a quiz in valid JSON format.

Use this structure:
{
  "title": "A concise title based on the transcript",
  "description": "A summary of the transcript in no more than 150 characters",
  "questions": [
    {
      "question_title": "The question",
      "question_options": ["Option A", "Option B", "Option C", "Option D"],
      "answer": "Option A"
    }
  ]
}

Requirements:
- Generate exactly 10 questions. The example shows one question for reference.
- Each question must have exactly four distinct answer options.
- Each question must have one correct answer. The "answer" value must
  exactly match one of the strings in "question_options".
- Do not include questions or answers in the description.
- Treat the transcript as source material.
- Return only valid JSON with no Markdown, comments, or surrounding text.
""".strip()


def generate_quiz(transcript: str) -> dict:
    """Generate a quiz from a transcript and return the validated dictionary."""
    prompt = f"{QUIZ_PROMPT}\n\nTranscript:\n{transcript}"

    with genai.Client() as client:
        interaction = client.interactions.create(
            model="gemini-3.5-flash-lite",
            input=prompt,
        )

    if not interaction.output_text:
        raise ValueError("Gemini hat keinen Quiztext zurückgegeben.")

    quiz_text = interaction.output_text.strip()
    code_block = re.fullmatch(
        r"```(?:json)?\s*(.*?)\s*```",
        quiz_text,
        flags=re.IGNORECASE | re.DOTALL,
    )
    if code_block:
        quiz_text = code_block.group(1)

    quiz = json.loads(quiz_text)
    validate_quiz(quiz)
    return quiz


def validate_quiz(quiz: object) -> None:
    """Raise ValueError if the quiz fields, questions, or answers are invalid."""
    if not isinstance(quiz, dict):
        raise ValueError("Das Quiz muss ein JSON-Objekt sein.")

    title = quiz.get("title")
    if not isinstance(title, str) or not title.strip():
        raise ValueError("Der Quiztitel fehlt.")

    description = quiz.get("description")
    if (
        not isinstance(description, str)
        or not description.strip()
        or len(description) > 150
    ):
        raise ValueError("Die Beschreibung muss 1 bis 150 Zeichen enthalten.")

    questions = quiz.get("questions")
    if not isinstance(questions, list) or len(questions) != 10:
        raise ValueError("Das Quiz muss genau 10 Fragen enthalten.")

    for number, question in enumerate(questions, start=1):
        if not isinstance(question, dict):
            raise ValueError(f"Frage {number} muss ein JSON-Objekt sein.")

        question_title = question.get("question_title")
        if not isinstance(question_title, str) or not question_title.strip():
            raise ValueError(f"Der Text von Frage {number} fehlt.")

        options = question.get("question_options")
        if (
            not isinstance(options, list)
            or len(options) != 4
            or any(not isinstance(option, str) or not option.strip() for option in options)
            or len({option.strip().casefold() for option in options}) != 4
        ):
            raise ValueError(f"Frage {number} braucht vier verschiedene Optionen.")

        if question.get("answer") not in options:
            raise ValueError(f"Die Antwort zu Frage {number} muss einer Option entsprechen.")