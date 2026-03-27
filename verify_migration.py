"""
Script de vérification finale que tous les changements sont en place
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'collecte_donnees.settings')
django.setup()

from enquete.models import Question, SessionUtilisateur, Reponse

print("=" * 70)
print("✅ VÉRIFICATION FINALE DES CHANGEMENTS")
print("=" * 70)

# Vérifier qu'aucune donnée n'a 'enseignant' à part pour historique des migrations
print("\n[1] Vérification des questions...")
questions_systeme = Question.objects.filter(statut_cible='systeme_educatif', is_deleted=False).count()
questions_enseignant = Question.objects.filter(statut_cible='enseignant', is_deleted=False).count()
print(f"    Questions pour 'systeme_educatif': {questions_systeme}")
print(f"    Questions pour 'enseignant': {questions_enseignant}")

print("\n[2] Vérification des sessions...")
sessions_systeme = SessionUtilisateur.objects.filter(statut='systeme_educatif', is_deleted=False).count()
sessions_enseignant = SessionUtilisateur.objects.filter(statut='enseignant', is_deleted=False).count()
print(f"    Sessions 'systeme_educatif': {sessions_systeme}")
print(f"    Sessions 'enseignant': {sessions_enseignant}")

print("\n[3] Vérification des réponses...")
reponses_systeme = Reponse.objects.filter(statut_utilisateur='systeme_educatif', is_deleted=False).count()
reponses_enseignant = Reponse.objects.filter(statut_utilisateur='enseignant', is_deleted=False).count()
print(f"    Réponses 'systeme_educatif': {reponses_systeme}")
print(f"    Réponses 'enseignant': {reponses_enseignant}")

print("\n[4] Vérification des STATUT_CHOICES...")
from enquete.models import Question as Q
print(f"    Choix disponibles: {dict(Q.STATUT_CHOICES)}")

print("\n" + "=" * 70)
if questions_enseignant == 0 and sessions_enseignant == 0 and reponses_enseignant == 0:
    print("✅ MIGRATION COMPLÈTE - Aucune donnée avec 'enseignant' trouvée!")
else:
    print("⚠️  ATTENTION - Il reste certaines données avec 'enseignant'")
print("=" * 70)
