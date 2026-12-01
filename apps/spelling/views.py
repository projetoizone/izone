import json

from django.http import JsonResponse
from django.views import View
from django.views.decorators.http import require_GET
from django.views.generic import TemplateView

from . import dicionario_aberto, word_bank
from .models import SpellingProgress

VALID_MODES = {"spelling", "braille-reading"}
MAX_POINTS_PER_ROUND = 50


def _empty_progress():
    return {
        "total_score": 0,
        "best_session_score": 0,
        "best_streak": 0,
        "words_solved": 0,
        "braille_words_solved": 0,
        "mastered_count": 0,
        "recent_words": [],
    }


def _parse_non_negative_int(value, *, max_value=None):
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError("Valor inteiro inválido.")
    if max_value is not None and value > max_value:
        raise ValueError("Valor acima do limite permitido.")
    return value


class GameView(TemplateView):
    template_name = "spelling/index.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["levels"] = word_bank.LEVEL_CHOICES
        context["default_level"] = word_bank.DEFAULT_LEVEL

        progress = None
        if self.request.user.is_authenticated:
            progress = SpellingProgress.objects.filter(user=self.request.user).first()
        context["initial_progress"] = progress.to_dict() if progress else _empty_progress()
        return context


@require_GET
def challenge(request):
    """Sorteia a palavra da próxima rodada do jogo conforme o nível selecionado."""
    level = request.GET.get("nivel", word_bank.DEFAULT_LEVEL)
    raw_exclude = request.GET.get("evitar", "")
    exclude = [item.strip() for item in raw_exclude.split(",") if item.strip()][:40]

    try:
        return JsonResponse(dicionario_aberto.challenge(level=level, exclude=exclude))
    except dicionario_aberto.DicionarioError as error:
        return JsonResponse({"error": str(error)}, status=502)


class ProgressView(View):
    """Consulta e atualiza o progresso persistido do usuário autenticado."""

    def get(self, request):
        if not request.user.is_authenticated:
            return JsonResponse({"error": "Autenticação necessária."}, status=401)
        progress, _ = SpellingProgress.objects.get_or_create(user=request.user)
        return JsonResponse(progress.to_dict())

    def post(self, request):
        if not request.user.is_authenticated:
            return JsonResponse({"error": "Autenticação necessária."}, status=401)

        try:
            payload = json.loads(request.body)
        except (json.JSONDecodeError, UnicodeDecodeError):
            return JsonResponse({"error": "JSON inválido."}, status=400)

        if not isinstance(payload, dict):
            return JsonResponse({"error": "Formato de dados inválido."}, status=400)

        try:
            points = _parse_non_negative_int(payload.get("points"), max_value=MAX_POINTS_PER_ROUND)
            session_score = _parse_non_negative_int(payload.get("session_score"))
            streak = _parse_non_negative_int(payload.get("streak"))
        except ValueError as error:
            return JsonResponse({"error": str(error)}, status=400)

        mode = payload.get("mode", "spelling")
        if mode not in VALID_MODES:
            return JsonResponse({"error": "Modo de jogo inválido."}, status=400)

        word = payload.get("word", "")
        if not isinstance(word, str) or not word.strip() or len(word.strip()) > 64:
            return JsonResponse({"error": "Palavra inválida."}, status=400)

        level = word_bank.normalize_level(payload.get("level"))

        progress, _ = SpellingProgress.objects.get_or_create(user=request.user)
        progress.record_solve(
            points=points,
            session_score=session_score,
            streak=streak,
            mode=mode,
            word=word,
            level=level,
        )
        return JsonResponse(progress.to_dict())
