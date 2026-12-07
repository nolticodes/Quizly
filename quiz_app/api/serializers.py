import re
from urllib.parse import parse_qs, urlsplit

from rest_framework import serializers

from ..models import Question, Quiz


class QuizCreateSerializer(serializers.Serializer):
    url = serializers.URLField(max_length=2048)

    def validate_url(self, value):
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
    class Meta:
        model = Question
        fields = (
            "id", "question_title", "question_options", "answer",
            "created_at", "updated_at",
        )


class QuizSerializer(serializers.ModelSerializer):
    questions = QuestionSerializer(many=True, read_only=True)

    class Meta:
        model = Quiz
        fields = (
            "id", "title", "description", "created_at", "updated_at",
            "video_url", "questions",
        )


class QuestionListSerializer(QuestionSerializer):
    class Meta(QuestionSerializer.Meta):
        fields = ("id", "question_title", "question_options", "answer")


class QuizListSerializer(QuizSerializer):
    questions = QuestionListSerializer(many=True, read_only=True)


class QuizUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Quiz
        fields = ("title", "description")