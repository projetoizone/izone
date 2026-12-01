from django.contrib import admin

from .models import MasteredWord, SpellingProgress


@admin.register(SpellingProgress)
class SpellingProgressAdmin(admin.ModelAdmin):
    list_display = ("user", "total_score", "best_session_score", "best_streak", "words_solved", "updated_at")
    search_fields = ("user__username",)


@admin.register(MasteredWord)
class MasteredWordAdmin(admin.ModelAdmin):
    list_display = ("word", "progress", "level", "mode", "times_solved", "last_solved_at")
    list_filter = ("level", "mode")
    search_fields = ("word", "progress__user__username")
