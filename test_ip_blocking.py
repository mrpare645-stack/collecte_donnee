"""
Script de test pour valider le système de blocage par IP
Crée une session complétée pour tester le blocage
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'collecte_donnees.settings')
django.setup()

from enquete.models import SessionUtilisateur, Question, Reponse
from django.utils import timezone

# IP de test
TEST_IP = '192.168.1.100'

print("=" * 60)
print("TEST DU SYSTÈME DE BLOCAGE PAR IP")
print("=" * 60)

# 1. Vérifier les sessions existantes avec cette IP
print("\n[1] Vérification des sessions existantes avec l'IP test...")
sessions_existantes = SessionUtilisateur.objects.filter(
    ip_address=TEST_IP,
    is_completed=True,
    is_deleted=False
)
print(f"    Sessions complétées trouvées: {sessions_existantes.count()}")

# 2. Créer une session de test complétée
print("\n[2] Création d'une session de test...")
try:
    session_test = SessionUtilisateur.objects.create(
        statut='eleve',
        ip_address=TEST_IP,
        user_agent='Test User Agent',
        is_completed=True,
        date_fin=timezone.now()
    )
    print(f"    ✅ Session créée avec ID: {session_test.id}")
    print(f"       IP: {session_test.ip_address}")
    print(f"       Statut: {session_test.get_statut_display()}")
    print(f"       Complétée: {session_test.is_completed}")
except Exception as e:
    print(f"    ❌ Erreur: {e}")
    session_test = None

# 3. Ajouter quelques réponses de test
if session_test:
    print("\n[3] Ajout de réponses de test...")
    questions = Question.objects.filter(
        statut_cible='eleve',
        est_active=True,
        is_deleted=False
    )[:2]
    
    for q in questions:
        try:
            reponse = Reponse.objects.create(
                question=q,
                session=session_test,
                valeur='Réponse de test',
                statut_utilisateur='eleve',
                temps_reponse=10
            )
            print(f"    ✅ Réponse ajoutée pour: {q.contenu[:50]}...")
        except Exception as e:
            print(f"    ⚠️  {e}")

# 4. Vérifier que la session est complète
print("\n[4] Vérification de la session...")
session_check = SessionUtilisateur.objects.filter(
    ip_address=TEST_IP,
    is_deleted=False,
    is_completed=True
).first()

if session_check:
    print(f"    ✅ Session trouvée et complétée")
    print(f"       ID: {session_check.id}")
    print(f"       Nombre de réponses: {session_check.get_reponses_count()}")
    print(f"       Durée: {session_check.get_duration():.0f}s")
else:
    print(f"    ❌ Sessions complétée non trouvée")

# 5. Tester la logique de blocage
print("\n[5] Test de blocage (simulation)...")
session_bloquer = SessionUtilisateur.objects.filter(
    ip_address=TEST_IP,
    is_deleted=False,
    is_completed=True
).first()

if session_bloquer:
    print(f"    ✅ IP {TEST_IP} devrait être BLOQUÉE")
    print(f"       Message: 'Vous avez déjà participé le {session_bloquer.created_at.strftime('%d/%m/%Y à %H:%M')}'")
else:
    print(f"    ❌ IP {TEST_IP} ne devrait pas être bloquée (aucune session trouvée)")

print("\n" + "=" * 60)
print("✅ TEST TERMINÉ")
print("=" * 60)
print(f"\nPour tester manuellement:")
print(f"  1. Ouvrez http://localhost:8000")
print(f"  2. Remplissez le questionnaire")
print(f"  3. Complétez-le")
print(f"  4. Réactualisez la page")
print(f"  5. Vous devriez voir le message 'Merci de votre participation!'")
print()
