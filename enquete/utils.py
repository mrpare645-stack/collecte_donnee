"""Utilitaires pour l'application enquête"""
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from django.utils import timezone
from datetime import timedelta
import re


def paginate_queryset(queryset, request, per_page=15):
    """Paginer un queryset"""
    paginator = Paginator(queryset, per_page)
    page_number = request.GET.get('page', 1)
    
    try:
        page_obj = paginator.page(page_number)
    except PageNotAnInteger:
        page_obj = paginator.page(1)
    except EmptyPage:
        page_obj = paginator.page(paginator.num_pages)
    
    return page_obj


def validate_text_input(text, min_length=3, max_length=1000):
    """Valider une saisie texte"""
    if not text:
        return False, "Le champ ne peut pas être vide."
    
    text = text.strip()
    if len(text) < min_length:
        return False, f"Le texte doit contenir au moins {min_length} caractères."
    
    if len(text) > max_length:
        return False, f"Le texte ne doit pas dépasser {max_length} caractères."
    
    return True, text


def sanitize_input(input_str):
    """Nettoyer une entrée"""
    if not input_str:
        return ""
    
    # Supprimer les caractères dangereux
    dangerous_chars = ['<', '>', '"', "'", '&']
    for char in dangerous_chars:
        input_str = input_str.replace(char, '')
    
    return input_str.strip()


def get_date_range(days=30):
    """Obtenir une plage de dates"""
    end_date = timezone.now()
    start_date = end_date - timedelta(days=days)
    return start_date, end_date


def calculate_completion_rate(total_sessions, completed_sessions):
    """Calculer le taux de complétion"""
    if total_sessions == 0:
        return 0
    return (completed_sessions / total_sessions) * 100


def format_duration(seconds):
    """Formater une durée en secondes"""
    if seconds < 60:
        return f"{int(seconds)}s"
    elif seconds < 3600:
        minutes = int(seconds // 60)
        secs = int(seconds % 60)
        return f"{minutes}m {secs}s"
    else:
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        return f"{hours}h {minutes}m"


class ResponseAnalytics:
    """Analyse des réponses"""
    
    @staticmethod
    def get_yesno_distribution(question):
        """Distribution Oui/Non pour une question"""
        from .models import Reponse
        
        reponses = Reponse.objects.filter(question=question, is_deleted=False)
        oui_count = reponses.filter(valeur='oui').count()
        non_count = reponses.filter(valeur='non').count()
        total = oui_count + non_count
        
        if total == 0:
            return {'oui': 0, 'non': 0}
        
        return {
            'oui': (oui_count / total) * 100,
            'non': (non_count / total) * 100,
            'total': total
        }
    
    @staticmethod
    def get_multiple_choice_distribution(question):
        """Distribution pour QCM"""
        from .models import Reponse
        
        reponses = Reponse.objects.filter(question=question, is_deleted=False)
        distribution = {}
        
        for reponse in reponses:
            if reponse.valeur not in distribution:
                distribution[reponse.valeur] = 0
            distribution[reponse.valeur] += 1
        
        total = sum(distribution.values())
        if total == 0:
            return distribution
        
        # Convertir en pourcentages
        return {k: (v / total) * 100 for k, v in distribution.items()}
    
    @staticmethod
    def get_response_time_stats(session):
        """Statistiques de temps de réponse"""
        from .models import Reponse
        
        reponses = Reponse.objects.filter(session=session, is_deleted=False)
        temps_values = [r.temps_reponse for r in reponses if r.temps_reponse > 0]
        
        if not temps_values:
            return {'moyen': 0, 'min': 0, 'max': 0}
        
        return {
            'moyen': sum(temps_values) / len(temps_values),
            'min': min(temps_values),
            'max': max(temps_values),
        }


class ExportFormats:
    """Formats d'export"""
    
    @staticmethod
    def get_csv_headers():
        return ['Session ID', 'Statut', 'Question', 'Réponse', 'Date', 'Durée (s)']
    
    @staticmethod
    def get_json_format(session):
        """Format JSON d'une session"""
        return {
            'id': session.id,
            'statut': session.get_statut_display(),
            'completed': session.is_completed,
            'duration': session.get_duration(),
            'reponses_count': session.get_reponses_count(),
            'created_at': session.created_at.isoformat(),
        }
