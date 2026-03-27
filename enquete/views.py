from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.views.decorators.http import require_http_methods
from django.http import HttpResponse, JsonResponse
from django.db.models import Count, Q, Avg, F
from django.utils import timezone
from .models import Question, Choix, SessionUtilisateur, Reponse
import csv
from datetime import datetime, timedelta

STATUT_META = {
    'eleve': {
        'display': 'Élèves',
        'emoji': '🎓',
        'badge': 'Élèves',
    },
    'parent': {
        'display': 'Parents',
        'emoji': '',
        'badge': 'Parents',
    },
    'systeme_educatif': {
        'display': 'Système éducatif',
        'emoji': '',
        'badge': 'Système éducatif',
    },
    'enseignant': {
        'display': 'Enseignants',
        'emoji': '',
        'badge': 'Enseignants',
    },
    'educateur': {
        'display': 'Éducateurs',
        'emoji': '',
        'badge': 'Éducateurs',
    },
    'proviseur': {
        'display': 'Proviseurs',
        'emoji': '',
        'badge': 'Proviseurs',
    },
    'censeur': {
        'display': 'Censeurs',
        'emoji': '',
        'badge': 'Censeurs',
    },
}


def get_client_ip(request):
    """Récupérer l'IP du client"""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip


@require_http_methods(["GET", "POST"])
def accueil(request):
    """Page d'accueil avec choix du statut"""
    client_ip = get_client_ip(request)
    
    
    if request.method == 'POST':
        statut = request.POST.get('statut', '').strip()
        
        # Validation
        if not statut:
            messages.error(request, "Veuillez choisir un statut.")
            return redirect('accueil')
        
        if statut not in ['eleve', 'parent', 'systeme_educatif']:
            messages.error(request, "Statut invalide.")
            return redirect('accueil')

        # Si c'est le système éducatif, on redirige vers le choix du rôle précis
        if statut == 'systeme_educatif':
            return redirect('choix_role_systeme')
        
        # Créer la session
        try:
            session = SessionUtilisateur.objects.create(
                statut=statut,
                ip_address=client_ip,
                user_agent=request.META.get('HTTP_USER_AGENT', ''),
            )
            request.session['session_id'] = session.id
            messages.success(request, f"Bienvenue, {session.get_statut_display()}!")
            return redirect('questionnaire')
        except Exception as e:
            messages.error(request, "Erreur lors de la création de la session.")
            return redirect('accueil')
    
    # Statistiques rapides pour affichage
    total_sessions = SessionUtilisateur.objects.filter(is_deleted=False).count()
    
    # Compter les questions par statut (y compris anciens statuts migrés)
    questions_par_statut = {}
    for statut in ['eleve', 'parent', 'enseignant', 'educateur', 'proviseur', 'censeur']:
        count = Question.objects.filter(
            statut_cible=statut,
            est_active=True,
            is_deleted=False
        ).count()
        meta = STATUT_META.get(statut, {'display': statut, 'emoji': ''})
        questions_par_statut[statut] = {
            'display': meta['display'],
            'count': count,
            'emoji': meta['emoji'],
        }
    
    participants_par_statut = SessionUtilisateur.objects.filter(is_deleted=False).values('statut').annotate(count=Count('id'))
    participation_data = {
        'eleve': 0,
        'parent': 0,
        'systeme_educatif': 0,
        'enseignant': 0,
        'educateur': 0,
        'proviseur': 0,
        'censeur': 0,
    }
    for item in participants_par_statut:
        statut_key = item['statut']
        if statut_key in participation_data:
            participation_data[statut_key] = item['count']
        elif statut_key == 'systeme_educatif':
            participation_data['systeme_educatif'] = item['count']

    context = {
        'total_sessions': total_sessions,
        'total_questions': Question.objects.filter(est_active=True, is_deleted=False).count(),
        'questions_par_statut': questions_par_statut,
        'deja_participe': False,
        'participation_data': participation_data,
        'systeme_educatif_total': sum([participation_data.get(k, 0) for k in ['enseignant', 'educateur', 'proviseur', 'censeur', 'systeme_educatif']]),
    }
    return render(request, 'enquete/accueil.html', context)


@require_http_methods(["GET", "POST"])
def choix_role_systeme(request):
    """Page intermédiaire pour choisir son rôle dans le système éducatif"""
    client_ip = get_client_ip(request)
    
    if request.method == 'POST':
        statut = request.POST.get('statut', '').strip()
        
        if statut not in ['enseignant', 'educateur', 'proviseur', 'censeur']:
            messages.error(request, "Rôle invalide.")
            return redirect('choix_role_systeme')
            
        try:
            session = SessionUtilisateur.objects.create(
                statut=statut,
                ip_address=client_ip,
                user_agent=request.META.get('HTTP_USER_AGENT', ''),
            )
            request.session['session_id'] = session.id
            messages.success(request, f"Bienvenue, {session.get_statut_display()}!")
            return redirect('questionnaire')
        except Exception as e:
            messages.error(request, "Erreur lors de la création de la session.")
            return redirect('accueil')

    context = {
        'roles': STATUT_META
    }
    return render(request, 'enquete/choix_role_systeme.html', context)

@require_http_methods(["GET", "POST"])
def questionnaire(request):
    """Page du questionnaire"""
    session_id = request.session.get('session_id')
    client_ip = get_client_ip(request)
    
    if not session_id:
        messages.error(request, "Session expirée. Veuillez recommencer.")
        return redirect('accueil')
    
    try:
        session = SessionUtilisateur.objects.get(id=session_id, is_deleted=False)
    except SessionUtilisateur.DoesNotExist:
        messages.error(request, "Session introuvable.")
        return redirect('accueil')
    
    # Vérifier que l'IP correspond à la session (sécurité)
    if session.ip_address and session.ip_address != client_ip:
        messages.error(request, "Erreur de sécurité: IP address ne correspond pas.")
        return redirect('accueil')
    
    if session.is_completed:
        messages.warning(request, "Vous avez déjà complété ce questionnaire.")
        return redirect('confirmation')
    
    # Récupérer les questions actives
    questions = Question.objects.filter(
        statut_cible=session.statut,
        est_active=True,
        is_deleted=False
    ).prefetch_related('choix').order_by('ordre')
    
    if request.method == 'POST':
        errors = []
        
        # Valider toutes les réponses
        for question in questions:
            if question.est_obligatoire:
                reponse_valeur = request.POST.get('question_{}'.format(question.id), '').strip()
                
                if not reponse_valeur:
                    errors.append(f"La question '{question.contenu[:50]}' est obligatoire.")
                elif question.type_question == 'texte' and len(reponse_valeur) < 3:
                    # Validation supplémentaire pour texte - seulement si réponse non-vide
                    errors.append(f"La réponse à '{question.contenu[:50]}' doit contenir au moins 3 caractères.")
        
        if errors:
            for error in errors:
                messages.error(request, error)
            return redirect('questionnaire')
        
        # Enregistrer les réponses
        try:
            for question in questions:
                reponse_valeur = request.POST.get('question_{}'.format(question.id), '').strip()
                if reponse_valeur:
                    Reponse.objects.create(
                        question=question,
                        session=session,
                        valeur=reponse_valeur,
                        statut_utilisateur=session.statut,
                        temps_reponse=0
                    )
            
            # Marquer la session comme complétée
            session.complete()
            messages.success(request, "Merci pour votre participation!")
            return redirect('confirmation')
        except Exception as e:
            messages.error(request, f"Erreur lors de l'enregistrement: {str(e)}")
            return redirect('questionnaire')
    
    context = {
        'questions': questions,
        'session': session,
        'total_questions': questions.count(),
    }
    return render(request, 'enquete/questionnaire.html', context)


def confirmation(request):
    """Page de confirmation"""
    session_id = request.session.get('session_id')
    if not session_id:
        return redirect('accueil')
    
    try:
        session = SessionUtilisateur.objects.get(id=session_id)
    except SessionUtilisateur.DoesNotExist:
        return redirect('accueil')
    
    context = {
        'session': session,
        'reponses_count': session.get_reponses_count(),
    }
    return render(request, 'enquete/confirmation.html', context)


def statistiques(request):
    import logging
    logger = logging.getLogger(__name__)

    # Filtres
    statut_filter = request.GET.get('statut', '')
    date_debut = request.GET.get('date_debut', '')
    date_fin = request.GET.get('date_fin', '')

    # Base queries
    sessions_query = SessionUtilisateur.objects.filter(is_deleted=False)
    reponses_query = Reponse.objects.filter(is_deleted=False)

    # Appliquer filtres
    if statut_filter:
        sessions_query = sessions_query.filter(statut=statut_filter)
        reponses_query = reponses_query.filter(statut_utilisateur=statut_filter)

    if date_debut:
        try:
            debut = datetime.strptime(date_debut, '%Y-%m-%d')
            sessions_query = sessions_query.filter(created_at__gte=debut)
        except:
            pass

    if date_fin:
        try:
            fin = datetime.strptime(date_fin, '%Y-%m-%d')
            fin = fin + timedelta(days=1)
            sessions_query = sessions_query.filter(created_at__lt=fin)
        except:
            pass

    # Statistiques globales
    total_reponses = reponses_query.count()
    total_sessions = sessions_query.count()
    sessions_completed = sessions_query.filter(is_completed=True).count()
    taux_completion = (sessions_completed / total_sessions * 100) if total_sessions > 0 else 0

    # Durée moyenne (en secondes)
    sessions_terminees = sessions_query.filter(is_completed=True)
    duree_moyenne = 0
    if sessions_terminees.exists():
        duree_moyenne = sum(s.get_duration() for s in sessions_terminees) / sessions_terminees.count()

    # Réponses par statut
    reponses_par_statut = sessions_query.values('statut').annotate(count=Count('id')).order_by('-count')
    reponses_par_statut_formatted = [
        {'statut_utilisateur': item['statut'], 'count': item['count']}
        for item in reponses_par_statut
    ]

    # --------------------------------------------------------------
    # ANALYSE COMPLÈTE DES QUESTIONS PAR STATUT
    # --------------------------------------------------------------
    questions_par_statut = {}

    for statut in ['eleve', 'parent', 'enseignant', 'educateur', 'proviseur', 'censeur']:
        questions = Question.objects.filter(
            statut_cible=statut,
            est_active=True,
            is_deleted=False
        ).order_by('ordre')

        # Log pour debug (à voir dans la console)
        logger.info(f"Statut {statut} : {questions.count()} questions trouvées")
        for q in questions:
            logger.info(f"  - {q.id} : {q.contenu[:50]} ({q.type_question})")

        questions_par_statut[statut] = []
        for q in questions:
            reponses = reponses_query.filter(question=q)
            total = reponses.count()

            if q.type_question == 'oui_non':
                oui = reponses.filter(valeur='oui').count()
                stats = {
                    'type': 'oui_non',
                    'total': total,
                    'oui': round((oui / total * 100), 1) if total > 0 else 0,
                    'non': round(((total - oui) / total * 100), 1) if total > 0 else 0,
                }
            elif q.type_question == 'qcm':
                choix_stats = []
                for choix in q.choix.all():
                    count = reponses.filter(valeur=choix.texte).count()
                    pourcent = round((count / total * 100), 1) if total > 0 else 0
                    choix_stats.append({
                        'texte': choix.texte,
                        'count': count,
                        'pourcent': pourcent,
                    })
                stats = {
                    'type': 'qcm',
                    'total': total,
                    'choix': choix_stats,
                }
            else:  # texte
                reponses_texte = list(reponses.values_list('valeur', flat=True)[:20])
                stats = {
                    'type': 'texte',
                    'total': total,
                    'reponses': reponses_texte,
                    'plus': total > 20,
                }

            questions_par_statut[statut].append({
                'id': q.id,
                'contenu': q.contenu,
                'type': q.type_question,
                'stats': stats,
            })

    # Réponses détaillées (optionnel)
    all_reponses = reponses_query.select_related('question').order_by('-created_at')[:100]
    questions_avec_reponses = {}
    for reponse in all_reponses:
        question_id = reponse.question.id
        if question_id not in questions_avec_reponses:
            questions_avec_reponses[question_id] = {
                'question': reponse.question,
                'reponses': []
            }
        questions_avec_reponses[question_id]['reponses'].append({
            'valeur': reponse.valeur,
            'statut': reponse.statut_utilisateur,
            'date': reponse.created_at,
        })

    # Pour compatibilité, générer aussi tendances (si d'autres templates l'utilisent)
    tendances = {}
    for statut, questions in questions_par_statut.items():
        tendances[statut] = {}
        for q in questions:
            if q['type'] == 'oui_non':
                tendances[statut][q['contenu']] = {
                    'oui': q['stats']['oui'],
                    'non': q['stats']['non'],
                }


    context = {
        'total_reponses': total_reponses,
        'total_sessions': total_sessions,
        'sessions_completed': sessions_completed,
        'taux_completion': taux_completion,
        'duree_moyenne': duree_moyenne,  # maintenant défini
        'reponses_par_statut': reponses_par_statut_formatted,
        'tendances': tendances,
        'questions_par_statut': questions_par_statut,
        'questions_avec_reponses': questions_avec_reponses,
        'statut_filter': statut_filter,
        'date_debut': date_debut,
        'date_fin': date_fin,
    }
    return render(request, 'enquete/statistiques.html', context)


def export_reponses_csv(request):
    """Export des réponses en CSV"""
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="reponses_enquete.csv"'
    
    writer = csv.writer(response)
    writer.writerow(['Session ID', 'Statut', 'Question', 'Réponse', 'Date', 'Durée session (s)'])
    
    sessions = SessionUtilisateur.objects.filter(is_deleted=False)
    for session in sessions:
        for reponse in session.reponses.filter(is_deleted=False):
            writer.writerow([
                session.id,
                session.get_statut_display(),
                reponse.question.contenu,
                reponse.valeur,
                reponse.created_at.strftime('%d/%m/%Y %H:%M:%S'),
                f"{session.get_duration():.0f}"
            ])
    
    return response


def statistiques_json(request):
    """API pour les statistiques (pour AJAX si besoin)"""
    # Statistiques rapides sans réponses détaillées
    total_sessions = SessionUtilisateur.objects.filter(is_deleted=False).count()
    completed_sessions = SessionUtilisateur.objects.filter(is_deleted=False, is_completed=True).count()
    total_reponses = Reponse.objects.filter(is_deleted=False).count()
    
    statut_dist = list(SessionUtilisateur.objects.filter(
        is_deleted=False
    ).values('statut').annotate(count=Count('id')))
    
    return JsonResponse({
        'total_sessions': total_sessions,
        'completed_sessions': completed_sessions,
        'total_reponses': total_reponses,
        'taux_completion': (completed_sessions / total_sessions * 100) if total_sessions > 0 else 0,
        'statut_distribution': statut_dist
    })
