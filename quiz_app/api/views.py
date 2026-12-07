from pathlib import Path
from tempfile import TemporaryDirectory

from django.db import transaction
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from auth_app.api.authentication import CookieJWTAuthentication

from ..models import Question, Quiz
from ..services import download_audio, generate_quiz, transcribe_audio
from .serializers import QuizCreateSerializer, QuizSerializer


class QuizListCreateView(APIView):
    authentication_classes = [CookieJWTAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = QuizCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        video_url = serializer.validated_data["url"]

        with TemporaryDirectory() as temp_dir:
            audio_path = str(Path(temp_dir) / "audio")
            download_audio(video_url, audio_path)
            transcript = transcribe_audio(audio_path)

        quiz_data = generate_quiz(transcript)

        with transaction.atomic():
            quiz = Quiz.objects.create(
                owner=request.user,
                title=quiz_data["title"],
                description=quiz_data["description"],
                video_url=video_url,
            )

            for question_data in quiz_data["questions"]:
                Question.objects.create(
                    quiz=quiz,
                    question_title=question_data["question_title"],
                    question_options=question_data["question_options"],
                    answer=question_data["answer"],
                )

        return Response(QuizSerializer(quiz).data, status=status.HTTP_201_CREATED)