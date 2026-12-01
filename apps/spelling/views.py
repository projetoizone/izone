from django.http import JsonResponse
from django.views.decorators.http import require_GET
from django.views.generic import TemplateView

from . import dicionario_aberto, word_bank


class GameView(TemplateView):
    template_name = "spelling/index.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["levels"] = word_bank.LEVEL_CHOICES
        context["default_level"] = word_bank.DEFAULT_LEVEL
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
