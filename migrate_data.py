"""
Script pour migrer les données existantes de 'enseignant' vers 'systeme_educatif'
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'collecte_donnees.settings')
django.setup()

from enquete.models import Question, SessionUtilisateur, Reponse

print("=" * 70)
print("MIGRATION DES DONNÉES: enseignant → systeme_educatif")
print("=" * 70)

# 1. Migrer les questions
print("\n[1] Migration des questions...")
questions_count = Question.objects.filter(statut_cible='enseignant', is_deleted=False).count()
print(f"    Questions à migrer: {questions_count}")

for q in Question.objects.filter(statut_cible='enseignant', is_deleted=False):
    q.statut_cible = 'systeme_educatif'
    q.save()
    print(f"    ✓ Migrée: {q.contenu[:50]}...")

# 2. Migrer les sessions
print("\n[2] Migration des sessions...")
sessions_count = SessionUtilisateur.objects.filter(statut='enseignant', is_deleted=False).count()
print(f"    Sessions à migrer: {sessions_count}")

for s in SessionUtilisateur.objects.filter(statut='enseignant', is_deleted=False):
    s.statut = 'systeme_educatif'
    s.save()
    print(f"    ✓ Session {s.id} migrée")

# 3. Migrer les réponses
print("\n[3] Migration des réponses...")
reponses_count = Reponse.objects.filter(statut_utilisateur='enseignant', is_deleted=False).count()
print(f"    Réponses à migrer: {reponses_count}")

for r in Reponse.objects.filter(statut_utilisateur='enseignant', is_deleted=False):
    r.statut_utilisateur = 'systeme_educatif'
    r.save()

print(f"    ✓ {reponses_count} réponses migrées")

print("\n" + "=" * 70)
print("✅ Migration terminée avec succès!")
print("=" * 70)
