# Quizly

Quizly turns YouTube videos into multiple-choice quizzes. The Django backend downloads the audio with yt-dlp, transcribes it locally with Whisper, and sends the transcript to Gemini Flash to generate a quiz. Each quiz contains ten questions with four answer options each.

The provided frontend runs separately and communicates with the backend through a REST API. [Quizly frontend by Developer Akademie](https://github.com/Developer-Akademie-Backendkurs/project.Quizly)

## Features

- User registration and login with JWT authentication via HttpOnly cookies
- Quiz generation from YouTube video links
- Personal quiz library with questions and answers
- Edit quiz titles and descriptions or delete quizzes

## Tech Stack

| Area | Technology |
| --- | --- |
| Backend | Python, Django, Django REST Framework |
| Authentication | Simple JWT, HttpOnly cookies |
| Audio download and transcription | yt-dlp, FFmpeg, OpenAI Whisper (`turbo`) |
| Quiz generation | Google Gen AI SDK, Gemini Flash (`gemini-3.5-flash-lite`) |

## Local Setup

### Prerequisites

- Python and Git
- **FFmpeg installed system-wide and available on your `PATH`**. Whisper uses it to read audio files.
- A Gemini API key from [Google AI Studio](https://aistudio.google.com/apikey)

On macOS with Homebrew, install FFmpeg and verify the installation:

```bash
brew install ffmpeg
ffmpeg -version
```

### Start the Backend

From the project directory containing `manage.py`, create and activate a virtual environment and install the dependencies:

```bash
python3 -m venv env
source env/bin/activate
python -m pip install -r requirements.txt
```

If you do not already have a `.env` file, create one from the template:

```bash
cp .env.template .env
```

Fill in the values from the template and add your Gemini API key to `.env`:

```dotenv
GEMINI_API_KEY=your_api_key
```

The key must be available as an environment variable when Django starts. If your local configuration does not load `.env` automatically, export `GEMINI_API_KEY` in the terminal where you run Django. Keep `.env` out of version control.

Apply the database migrations and start the development server:

```bash
python manage.py migrate
python manage.py runserver
```

The API runs at `http://127.0.0.1:8000/api/`.

### Start the Frontend

If you have not cloned the frontend yet, run this from the backend project directory:

```bash
git clone https://github.com/Developer-Akademie-Backendkurs/project.Quizly.git frontend
```

Open `frontend/` as a separate folder in VS Code and start `index.html` with **Live Server**. You can also start a local web server from the `frontend/` directory:

```bash
python3 -m http.server 5500 --bind 127.0.0.1
```

Open `http://127.0.0.1:5500/`, or use the port shown by Live Server. Use `127.0.0.1` for both servers so cookie authentication works locally. Add the exact frontend origin to `CORS_ALLOWED_ORIGINS` in `core/settings.py` and enable credentials:

```python
CORS_ALLOWED_ORIGINS = [
    "http://127.0.0.1:5500",
    "http://127.0.0.1:5501",
]
CORS_ALLOW_CREDENTIALS = True
```

## API Endpoints

| Method | Path | Description |
| --- | --- | --- |
| POST | `/api/register/` | Create a user account |
| POST | `/api/login/` | Sign in and set the access and refresh cookies |
| POST | `/api/token/refresh/` | Issue a new access cookie using the refresh token |
| POST | `/api/logout/` | Revoke the current refresh token and clear both cookies |
| GET | `/api/quizzes/` | List the signed-in user's quizzes |
| POST | `/api/quizzes/` | Generate a quiz from a YouTube video |
| GET | `/api/quizzes/{id}/` | Retrieve an owned quiz with its questions |
| PATCH | `/api/quizzes/{id}/` | Update the title or description of an owned quiz |
| DELETE | `/api/quizzes/{id}/` | Delete an owned quiz and its questions |

The quiz endpoints require authentication. To create a quiz, send a JSON body with a YouTube video URL:

```json
{
  "url": "https://www.youtube.com/watch?v=YE7VzlLtp-4"
}
```

## Try It Out

Register an account, sign in, and enter a YouTube video URL. Start with a short video that contains spoken audio. Whisper may download its model on the first run, and transcription time depends on the video length and your hardware. The API returns `201 Created` once the quiz and its questions have been saved.