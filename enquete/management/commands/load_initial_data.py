"""Script pour charger les données de test initiales"""
from django.core.management.base import BaseCommand
from enquete.models import Question, Choix


class Command(BaseCommand):
    help = "Charger les questions par défaut pour tester"

    def handle(self, *args, **options):
        # Questions pour élèves
        questions_eleves = [
            {
                'contenu': 'Avez-vous rencontré des difficultés dans vos études cette année?',
                'statut_cible': 'eleve',
                'type_question': 'oui_non',
                'ordre': 1,
            },
            {
                'contenu': 'Pensez-vous que vos enseignants vous aident suffisamment?',
                'statut_cible': 'eleve',
                'type_question': 'oui_non',
                'ordre': 2,
            },
            {
                'contenu': 'Qu\'est-ce qui vous a posé le plus de problèmes?',
                'statut_cible': 'eleve',
                'type_question': 'qcm',
                'ordre': 3,
            },
            {
                'contenu': 'Décrivez vos principaux défis académiques',
                'statut_cible': 'eleve',
                'type_question': 'texte',
                'ordre': 4,
            },
        ]

        # Questions pour parents
        questions_parents = [
            {
                'contenu': 'Votre enfant a-t-il des difficultés scolaires?',
                'statut_cible': 'parent',
                'type_question': 'oui_non',
                'ordre': 1,
            },
            {
                'contenu': 'Recevez-vous régulièrement des nouvelles de l\'école?',
                'statut_cible': 'parent',
                'type_question': 'oui_non',
                'ordre': 2,
            },
            {
                'contenu': 'Quel que soit le principal obstacle académique?',
                'statut_cible': 'parent',
                'type_question': 'qcm',
                'ordre': 3,
            },
            {
                'contenu': 'Comment pourrait-on mieux soutenir votre enfant?',
                'statut_cible': 'parent',
                'type_question': 'texte',
                'ordre': 4,
            },
        ]

        # Questions pour système éducatif
        questions_systeme_educatif = [
            {
                'contenu': 'Avez-vous des élèves en difficulté dans votre classe?',
                'statut_cible': 'systeme_educatif',
                'type_question': 'oui_non',
                'ordre': 1,
            },
            {
                'contenu': 'Pensez-vous que les ressources actuelles sont suffisantes?',
                'statut_cible': 'systeme_educatif',
                'type_question': 'oui_non',
                'ordre': 2,
            },
            {
                'contenu': 'Quel est le principal défi que vous rencontrez?',
                'statut_cible': 'systeme_educatif',
                'type_question': 'qcm',
                'ordre': 3,
            },
            {
                'contenu': 'Quelles améliorations proposeriez-vous?',
                'statut_cible': 'systeme_educatif',
                'type_question': 'texte',
                'ordre': 4,
            },
        ]

        # Créer les questions
        all_questions = questions_eleves + questions_parents + questions_systeme_educatif
        
        for q_data in all_questions:
            q, created = Question.objects.get_or_create(
                contenu=q_data['contenu'],
                defaults={
                    'statut_cible': q_data['statut_cible'],
                    'type_question': q_data['type_question'],
                    'ordre': q_data['ordre'],
                }
            )
            
            if created:
                self.stdout.write(self.style.SUCCESS(f"✓ Question créée: {q.contenu[:50]}..."))
            else:
                self.stdout.write(f"~ Question existe déjà: {q.contenu[:50]}...")

        # Créer les choix pour les QCM
        choices_mapping = {
            1: ['Mathématiques', 'Français', 'Langues', 'Sciences', 'Autres'],
            2: ['Manque de motivation', 'Ressources insuffisantes', 'Manque d\'aide', 'Problèmes personnels', 'Autres'],
            3: ['Motivation insuffisante', 'Formation inadéquate', 'Classe surpeuplée', 'Manque de ressources', 'Autres'],
        }

        for statut, qcm_index in [('eleve', 3), ('parent', 3), ('systeme_educatif', 3)]:
            questions = Question.objects.filter(
                statut_cible=statut,
                type_question='qcm'
            )
            
            for i, q in enumerate(questions, 1):
                choices = choices_mapping.get(qcm_index, [])
                for order, choice_text in enumerate(choices, 1):
                    choix, created = Choix.objects.get_or_create(
                        question=q,
                        texte=choice_text,
                        defaults={'ordre': order}
                    )
                    if created:
                        self.stdout.write(f"  ✓ Choix ajouté: {choice_text}")

        self.stdout.write(self.style.SUCCESS('\n✅ Données de test chargées avec succès!'))
