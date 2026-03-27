from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.db.models import Count, Q
from .models import Question, Choix, Reponse, SessionUtilisateur
import csv
from django.http import HttpResponse


class ChoixInline(admin.TabularInline):
    """Formulaire inline pour les choix"""
    model = Choix
    extra = 2
    fields = ['texte', 'ordre', 'created_at']
    readonly_fields = ['created_at']


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    """Admin pour les questions"""
    list_display = ['contenu_truncate', 'type_question_badge', 'statut_cible', 'ordre', 'est_active', 'reponses_count', 'actions_button']
    list_filter = ['statut_cible', 'type_question', 'est_active', 'created_at']
    search_fields = ['contenu', 'description']
    ordering = ['ordre']
    fields = ['contenu', 'description', 'statut_cible', 'type_question', 'ordre', 'est_obligatoire', 'est_active', 'created_at', 'updated_at']
    readonly_fields = ['created_at', 'updated_at']
    inlines = [ChoixInline]
    actions = ['activate_questions', 'deactivate_questions', 'export_as_csv']

    def contenu_truncate(self, obj):
        return obj.contenu[:60] + "..." if len(obj.contenu) > 60 else obj.contenu
    contenu_truncate.short_description = "Contenu"

    def type_question_badge(self, obj):
        colors = {'qcm': '#3498db', 'oui_non': '#e74c3c', 'texte': '#2ecc71'}
        return format_html(
            '<span style="background-color: {}; color: white; padding: 3px 10px; border-radius: 3px;">{}</span>',
            colors.get(obj.type_question, '#95a5a6'),
            obj.get_type_question_display()
        )
    type_question_badge.short_description = "Type"

    def reponses_count(self, obj):
        count = obj.get_reponses_count()
        return format_html('<strong style="color: #3498db;">{}</strong>', count)
    reponses_count.short_description = "Réponses"

    def actions_button(self, obj):
        return format_html(
            '<a class="button" href="{}?question_id={}">Voir réponses</a>',
            reverse('admin:enquete_reponse_changelist'),
            obj.id
        )
    actions_button.short_description = "Actions"

    def activate_questions(self, request, queryset):
        updated = queryset.update(est_active=True)
        self.message_user(request, f"{updated} question(s) activée(s).")
    activate_questions.short_description = "Activer les questions sélectionnées"

    def deactivate_questions(self, request, queryset):
        updated = queryset.update(est_active=False)
        self.message_user(request, f"{updated} question(s) désactivée(s).")
    deactivate_questions.short_description = "Désactiver les questions sélectionnées"

    def export_as_csv(self, request, queryset):
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="questions.csv"'
        writer = csv.writer(response)
        writer.writerow(['Contenu', 'Type', 'Statut cible', 'Ordre', 'Actif', 'Nombre de réponses'])
        for obj in queryset:
            writer.writerow([obj.contenu, obj.get_type_question_display(), obj.get_statut_cible_display(), obj.ordre, obj.est_active, obj.get_reponses_count()])
        return response
    export_as_csv.short_description = "Exporter en CSV"


@admin.register(Choix)
class ChoixAdmin(admin.ModelAdmin):
    """Admin pour les choix"""
    list_display = ['texte', 'question', 'ordre', 'created_at']
    list_filter = ['question__statut_cible', 'created_at']
    search_fields = ['texte', 'question__contenu']
    ordering = ['question', 'ordre']
    fields = ['question', 'texte', 'ordre', 'created_at', 'updated_at']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(SessionUtilisateur)
class SessionUtilisateurAdmin(admin.ModelAdmin):
    """Admin pour les sessions"""
    list_display = ['session_info', 'statut_badge', 'is_completed_badge', 'created_at', 'duration', 'reponses_count']
    list_filter = ['statut', 'is_completed', 'created_at']
    search_fields = ['ip_address', 'user_agent']
    readonly_fields = ['created_at', 'updated_at', 'ip_address', 'user_agent', 'duration_display', 'reponses_display']
    fields = ['statut', 'ip_address', 'user_agent', 'is_completed', 'date_fin', 'created_at', 'updated_at', 'duration_display', 'reponses_display']
    actions = ['mark_completed', 'export_sessions_csv']

    def session_info(self, obj):
        return f"Session #{obj.id}"
    session_info.short_description = "Session"

    def statut_badge(self, obj):
        colors = {'eleve': '#3498db', 'parent': '#9b59b6', 'systeme_educatif': '#f39c12'}
        return format_html(
            '<span style="background-color: {}; color: white; padding: 3px 8px; border-radius: 3px;">{}</span>',
            colors.get(obj.statut, '#95a5a6'),
            obj.get_statut_display()
        )
    statut_badge.short_description = "Statut"

    def is_completed_badge(self, obj):
        if obj.is_completed:
            return format_html('<span style="color: green;">✓ Complétée</span>')
        return format_html('<span style="color: orange;">En cours</span>')
    is_completed_badge.short_description = "État"

    def duration(self, obj):
        duration_sec = obj.get_duration()
        if duration_sec < 60:
            return f"{int(duration_sec)}s"
        elif duration_sec < 3600:
            return f"{int(duration_sec // 60)}m"
        else:
            return f"{int(duration_sec // 3600)}h"
    duration.short_description = "Durée"

    def duration_display(self, obj):
        return f"{obj.get_duration():.0f} secondes"
    duration_display.short_description = "Durée de la session"

    def reponses_count(self, obj):
        count = obj.get_reponses_count()
        return format_html('<strong style="color: #2ecc71;">{}</strong>', count)
    reponses_count.short_description = "Réponses"

    def reponses_display(self, obj):
        reponses = obj.reponses.all()
        if not reponses:
            return "Aucune réponse"
        html = '<ul>'
        for reponse in reponses:
            html += f'<li><strong>{reponse.question.contenu[:50]}:</strong> {reponse.valeur[:100]}</li>'
        html += '</ul>'
        return format_html(html)
    reponses_display.short_description = "Détail des réponses"

    def mark_completed(self, request, queryset):
        updated = 0
        for session in queryset:
            if not session.is_completed:
                session.complete()
                updated += 1
        self.message_user(request, f"{updated} session(s) marquée(s) comme complétée(s).")
    mark_completed.short_description = "Marquer comme complétée"

    def export_sessions_csv(self, request, queryset):
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="sessions.csv"'
        writer = csv.writer(response)
        writer.writerow(['ID', 'Statut', 'Complétée', 'Durée (s)', 'Réponses', 'IP', 'Date création'])
        for obj in queryset:
            writer.writerow([
                obj.id,
                obj.get_statut_display(),
                'Oui' if obj.is_completed else 'Non',
                f"{obj.get_duration():.0f}",
                obj.get_reponses_count(),
                obj.ip_address or 'N/A',
                obj.created_at.strftime('%d/%m/%Y %H:%M:%S')
            ])
        return response
    export_sessions_csv.short_description = "Exporter en CSV"


@admin.register(Reponse)
class ReponseAdmin(admin.ModelAdmin):
    """Admin pour les réponses"""
    list_display = ['question_truncate', 'session_link', 'valeur_truncate', 'statut_utilisateur_badge', 'created_at']
    list_filter = ['statut_utilisateur', 'question__type_question', 'created_at', 'question__statut_cible']
    search_fields = ['valeur', 'question__contenu', 'session__id']
    readonly_fields = ['question', 'session', 'created_at', 'updated_at', 'temps_reponse']
    fields = ['question', 'session', 'valeur', 'statut_utilisateur', 'temps_reponse', 'created_at', 'updated_at']
    actions = ['export_reponses_csv']

    def question_truncate(self, obj):
        return obj.question.contenu[:50] + "..." if len(obj.question.contenu) > 50 else obj.question.contenu
    question_truncate.short_description = "Question"

    def session_link(self, obj):
        link = reverse('admin:enquete_sessionutilisateur_change', args=[obj.session.id])
        return format_html('<a href="{}">{}</a>', link, f"Session #{obj.session.id}")
    session_link.short_description = "Session"

    def valeur_truncate(self, obj):
        return obj.valeur[:50] + "..." if len(obj.valeur) > 50 else obj.valeur
    valeur_truncate.short_description = "Réponse"

    def statut_utilisateur_badge(self, obj):
        colors = {'eleve': '#3498db', 'parent': '#9b59b6', 'systeme_educatif': '#f39c12'}
        return format_html(
            '<span style="background-color: {}; color: white; padding: 3px 8px; border-radius: 3px;">{}</span>',
            colors.get(obj.statut_utilisateur, '#95a5a6'),
            obj.get_statut_utilisateur_display()
        )
    statut_utilisateur_badge.short_description = "Profil"

    def export_reponses_csv(self, request, queryset):
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="reponses.csv"'
        writer = csv.writer(response)
        writer.writerow(['Question', 'Session ID', 'Réponse', 'Profil', 'Date', 'Temps réponse (s)'])
        for obj in queryset:
            writer.writerow([
                obj.question.contenu,
                obj.session.id,
                obj.valeur,
                obj.get_statut_utilisateur_display(),
                obj.created_at.strftime('%d/%m/%Y %H:%M:%S'),
                obj.temps_reponse
            ])
        return response
    export_reponses_csv.short_description = "Exporter en CSV"
