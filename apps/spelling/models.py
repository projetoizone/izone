from django.conf import settings
from django.db import models
from django.utils import timezone


class SpellingProgress(models.Model):
    """Progresso acumulado do estudante no módulo Soletrando e Braille."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="spelling_progress",
    )
    total_score = models.PositiveIntegerField(default=0)
    best_session_score = models.PositiveIntegerField(default=0)
    best_streak = models.PositiveIntegerField(default=0)
    words_solved = models.PositiveIntegerField(default=0)
    braille_words_solved = models.PositiveIntegerField(default=0)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Progresso no Soletrando"
        verbose_name_plural = "Progressos no Soletrando"

    def __str__(self):
        return f"{self.user.username} — {self.total_score} pts"

    def record_solve(self, *, points, session_score, streak, mode="spelling", word="", level="facil"):
        """Registra uma palavra resolvida e atualiza recordes com segurança."""
        self.total_score += points
        self.best_session_score = max(self.best_session_score, session_score)
        self.best_streak = max(self.best_streak, streak)
        self.words_solved += 1
        if mode == "braille-reading":
            self.braille_words_solved += 1
        self.save()

        cleaned_word = word.strip().casefold()
        if cleaned_word:
            mastered, created = MasteredWord.objects.get_or_create(
                progress=self,
                word=cleaned_word,
                defaults={"level": level, "mode": mode},
            )
            if not created:
                mastered.times_solved += 1
                mastered.level = level
                mastered.mode = mode
                mastered.last_solved_at = timezone.now()
                mastered.save()

    def to_dict(self):
        return {
            "total_score": self.total_score,
            "best_session_score": self.best_session_score,
            "best_streak": self.best_streak,
            "words_solved": self.words_solved,
            "braille_words_solved": self.braille_words_solved,
            "mastered_count": self.mastered_words.count(),
            "recent_words": list(
                self.mastered_words.order_by("-last_solved_at").values_list("word", flat=True)[:15]
            ),
        }


class MasteredWord(models.Model):
    """Palavras já resolvidas pelo usuário (evita repetição e registra domínio)."""

    progress = models.ForeignKey(
        SpellingProgress,
        on_delete=models.CASCADE,
        related_name="mastered_words",
    )
    word = models.CharField(max_length=64)
    level = models.CharField(max_length=16, default="facil")
    mode = models.CharField(max_length=24, default="spelling")
    times_solved = models.PositiveIntegerField(default=1)
    last_solved_at = models.DateTimeField(default=timezone.now)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["progress", "word"], name="unique_progress_word"),
        ]
        ordering = ["-last_solved_at"]

    def __str__(self):
        return f"{self.word} ({self.times_solved}x)"
