import re
from urllib.parse import parse_qs, urlsplit

from rest_framework import serializers

from ..models import Question, Quiz


class QuizCreateSerializer(serializers.Serializer):
    """Validate the YouTube URL submitted for quiz creation."""

    url = serializers.URLField(max_length=2048)

    def validate_url(self, value):
        """Return a standard YouTube watch URL for a supported video link."""
        url = urlsplit(value)
        video_id = ""

        if url.scheme in {"http", "https"}:
            if url.netloc.lower() in {"youtube.com", "www.youtube.com", "m.youtube.com"}:
                if url.path == "/watch":
                    video_id = parse_qs(url.query).get("v", [""])[0]
            elif url.netloc.lower() == "youtu.be":
                video_id = url.path.strip("/")

        if not re.fullmatch(r"[A-Za-z0-9_-]{11}", video_id):
            raise serializers.ValidationError(
                "Bitte gib einen gültigen YouTube-Videolink ein."
            )

        return f"https://www.youtube.com/watch?v={video_id}"


class QuestionSerializer(serializers.ModelSerializer):
    """Serialize a quiz question with its answer options, answer, and timestamps."""

    class Meta:
        """Define the fields included in the full question representation."""

        model = Question
        fields = (
            "id", "question_title", "question_options", "answer",
            "created_at", "updated_at",
        )


class QuizSerializer(serializers.ModelSerializer):
    """Serialize a quiz with its metadata and nested questions."""

    questions = QuestionSerializer(many=True, read_only=True)

    class Meta:
        """Define the quiz fields returned by the serializer."""

        model = Quiz
        fields = (
            "id", "title", "description", "created_at", "updated_at",
            "video_url", "questions",
        )


class QuestionListSerializer(QuestionSerializer):
    """Serialize a question without its timestamps."""

    class Meta(QuestionSerializer.Meta):
        """Include the question ID, title, answer options, and correct answer."""

        fields = ("id", "question_title", "question_options", "answer")


class QuizListSerializer(QuizSerializer):
    """Serialize quizzes for list and detail responses without question timestamps."""

    questions = QuestionListSerializer(many=True, read_only=True)


class QuizUpdateSerializer(serializers.ModelSerializer):
    """Validate changes to a quiz's title and description."""

    class Meta:
        """Define the fields that can be updated."""

        model = Quiz
        fields = ("title", "description")