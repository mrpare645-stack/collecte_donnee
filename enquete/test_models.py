from django.test import TestCase, Client
from django.urls import reverse
from .models import Question, Choix, SessionUtilisateur, Reponse
from django.utils import timezone


class QuestionModelTest(TestCase):
    """Tests du modèle Question"""
    
    def setUp(self):
        self.question = Question.objects.create(
            contenu="Test question?",
            statut_cible='eleve',
            type_question='oui_non',
            ordre=1,
        )
    
    def test_question_creation(self):
        """Test création d'une question"""
        self.assertEqual(self.question.contenu, "Test question?")
        self.assertEqual(self.question.statut_cible, 'eleve')
        self.assertTrue(self.question.est_active)
    
    def test_question_soft_delete(self):
        """Test suppression logique"""
        self.assertFalse(self.question.is_deleted)
        self.question.soft_delete()
        self.assertTrue(self.question.is_deleted)
    
    def test_get_reponses_count(self):
        """Test comptage des réponses"""
        self.assertEqual(self.question.get_reponses_count(), 0)


class SessionUtilisateurModelTest(TestCase):
    """Tests du modèle SessionUtilisateur"""
    
    def setUp(self):
        self.session = SessionUtilisateur.objects.create(
            statut='eleve',
            ip_address='127.0.0.1'
        )
    
    def test_session_creation(self):
        """Test création d'une session"""
        self.assertEqual(self.session.statut, 'eleve')
        self.assertFalse(self.session.is_completed)
    
    def test_session_complete(self):
        """Test complétion d'une session"""
        self.session.complete()
        self.assertTrue(self.session.is_completed)
        self.assertIsNotNone(self.session.date_fin)
    
    def test_get_duration(self):
        """Test calcul de durée"""
        self.assertEqual(self.session.get_duration(), 0)
        self.session.complete()
        duration = self.session.get_duration()
        self.assertGreaterEqual(duration, 0)


class ReponseModelTest(TestCase):
    """Tests du modèle Reponse"""
    
    def setUp(self):
        self.question = Question.objects.create(
            contenu="Êtes-vous satisfait?",
            statut_cible='eleve',
            type_question='oui_non',
        )
        self.session = SessionUtilisateur.objects.create(
            statut='eleve',
        )
        self.reponse = Reponse.objects.create(
            question=self.question,
            session=self.session,
            valeur='oui',
            statut_utilisateur='eleve',
        )
    
    def test_reponse_creation(self):
        """Test création d'une réponse"""
        self.assertEqual(self.reponse.valeur, 'oui')
        self.assertEqual(self.reponse.question, self.question)
        self.assertEqual(self.reponse.session, self.session)
    
    def test_unique_reponse_per_question(self):
        """Test unicité: une réponse par question par session"""
        with self.assertRaises(Exception):
            Reponse.objects.create(
                question=self.question,
                session=self.session,
                valeur='non',
                statut_utilisateur='eleve',
            )


class ViewsTest(TestCase):
    """Tests des vues"""
    
    def setUp(self):
        self.client = Client()
        self.question = Question.objects.create(
            contenu="Test?",
            statut_cible='eleve',
            type_question='oui_non',
            est_active=True,
        )
    
    def test_accueil_view(self):
        """Test page d'accueil"""
        response = self.client.get(reverse('accueil'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'enquete/accueil.html')
    
    def test_accueil_post_valid(self):
        """Test POST valide sur accueil"""
        response = self.client.post(reverse('accueil'), {'statut': 'eleve'})
        self.assertEqual(response.status_code, 302)
        self.assertTrue(SessionUtilisateur.objects.filter(statut='eleve').exists())
    
    def test_accueil_post_invalid(self):
        """Test POST invalide sur accueil"""
        response = self.client.post(reverse('accueil'), {'statut': 'invalid'})
        self.assertEqual(response.status_code, 302)
    
    def test_questionnaire_without_session(self):
        """Test questionnaire sans session"""
        response = self.client.get(reverse('questionnaire'))
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('accueil'))
    
    def test_questionnaire_with_session(self):
        """Test questionnaire avec session valide"""
        session = SessionUtilisateur.objects.create(statut='eleve')
        self.client.session['session_id'] = session.id
        self.client.session.save()
        
        response = self.client.get(reverse('questionnaire'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'enquete/questionnaire.html')
    
    def test_statistiques_view(self):
        """Test page statistiques"""
        response = self.client.get(reverse('statistiques'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'enquete/statistiques.html')
    
    def test_export_reponses(self):
        """Test export CSV"""
        response = self.client.get(reverse('export_reponses'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'text/csv')