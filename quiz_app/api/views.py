from pathlib import Path
from tempfile import TemporaryDirectory

from django.db import transaction
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.exceptions import PermissionDenied
from rest_framework.generics import RetrieveUpdateDestroyAPIView

from auth_app.api.authentication import CookieJWTAuthentication

from ..models import Question, Quiz
from ..services import download_audio, generate_quiz, transcribe_audio
from .serializers import QuizCreateSerializer, QuizListSerializer, QuizSerializer, QuizUpdateSerializer


class QuizListCreateView(APIView):
    """List the authenticated user's quizzes and create quizzes from YouTube videos."""

    authentication_classes = [CookieJWTAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request):
        """Generate a quiz from a video's transcript and save it with its questions."""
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

    def get(self, request):
        """Return the user's quizzes with their questions, newest first."""
        quizzes = (
            Quiz.objects.filter(owner=request.user)
            .prefetch_related("questions")
            .order_by("-created_at", "-id")
        )
        serializer = QuizListSerializer(quizzes, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


class QuizDetailView(RetrieveUpdateDestroyAPIView):
    """Let quiz owners retrieve, partially update, or delete their quizzes."""

    authentication_classes = [CookieJWTAuthentication]
    permission_classes = [IsAuthenticated]
    http_method_names = ["get", "patch", "delete", "head", "options"]
    queryset = Quiz.objects.prefetch_related("questions")
    serializer_class = QuizListSerializer

    def get_object(self):
        """Look up the requested quiz and raise PermissionDenied for non-owners."""
        quiz = super().get_object()

        if quiz.owner_id != self.request.user.pk:
            raise PermissionDenied("Dieses Quiz gehört dir nicht.")

        return quiz

    def patch(self, request, *args, **kwargs):
        """Update the supplied title or description and return the updated quiz."""
        quiz = self.get_object()
        serializer = QuizUpdateSerializer(
            quiz,
            data=request.data,
            partial=True,
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(self.get_serializer(quiz).data)