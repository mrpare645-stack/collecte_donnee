from django.db import models
from django.utils import timezone

class BaseModel(models.Model):
    """Modèle de base avec timestamps et soft delete"""
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Créé le")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Modifié le")
    is_deleted = models.BooleanField(default=False, verbose_name="Supprimé")

    class Meta:
        abstract = True

    def soft_delete(self):
        """Suppression logique"""
        self.is_deleted = True
        self.save()

    def restore(self):
        """Restauration"""
        self.is_deleted = False
        self.save()


class Question(BaseModel):
    """Modèle Question amélioré"""
    STATUT_CHOICES = [
        ('eleve', 'Élève'),
        ('parent', 'Parent'),
        ('enseignant', 'Enseignant'),
        ('educateur', 'Éducateur'),
        ('proviseur', 'Proviseur'),
        ('censeur', 'Censeur'),
    ]

    TYPE_CHOICES = [
        ('qcm', 'QCM'),
        ('oui_non', 'Oui/Non'),
        ('texte', 'Texte'),
    ]

    contenu = models.TextField(verbose_name="Contenu")
    description = models.TextField(blank=True, null=True, verbose_name="Description")
    statut_cible = models.CharField(max_length=20, choices=STATUT_CHOICES, verbose_name="Statut cible")
    type_question = models.CharField(max_length=20, choices=TYPE_CHOICES, verbose_name="Type")
    ordre = models.IntegerField(default=0, verbose_name="Ordre")
    est_obligatoire = models.BooleanField(default=True, verbose_name="Obligatoire")
    est_active = models.BooleanField(default=True, verbose_name="Active")

    class Meta:
        ordering = ['ordre']
        verbose_name = "Question"
        verbose_name_plural = "Questions"
        indexes = [
            models.Index(fields=['statut_cible', 'est_active']),
            models.Index(fields=['type_question']),
        ]

    def __str__(self):
        return self.contenu[:100]

    def get_reponses_count(self):
        """Nombre total de réponses"""
        return Reponse.objects.filter(question=self, is_deleted=False).count()


class Choix(BaseModel):
    """Modèle Choix amélioré"""
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name='choix', verbose_name="Question")
    texte = models.CharField(max_length=255, verbose_name="Texte")
    ordre = models.IntegerField(default=0, verbose_name="Ordre")

    class Meta:
        ordering = ['ordre']
        verbose_name = "Choix"
        verbose_name_plural = "Choix"

    def __str__(self):
        return self.texte


class SessionUtilisateur(BaseModel):
    """Modèle Session amélioré"""
    statut = models.CharField(max_length=20, choices=Question.STATUT_CHOICES, verbose_name="Statut")
    ip_address = models.GenericIPAddressField(null=True, blank=True, verbose_name="Adresse IP")
    user_agent = models.TextField(blank=True, null=True, verbose_name="User Agent")
    is_completed = models.BooleanField(default=False, verbose_name="Complétée")
    date_fin = models.DateTimeField(null=True, blank=True, verbose_name="Date de fin")

    class Meta:
        ordering = ['-created_at']
        verbose_name = "Session utilisateur"
        verbose_name_plural = "Sessions utilisateur"
        indexes = [
            models.Index(fields=['statut', 'is_completed']),
            models.Index(fields=['created_at']),
        ]

    def __str__(self):
        return f"{self.get_statut_display()} - {self.created_at.strftime('%d/%m/%Y %H:%M')}"

    def get_statut_display(self):
        return dict(Question.STATUT_CHOICES).get(self.statut, self.statut)

    def get_duration(self):
        """Durée de la session en secondes"""
        end = self.date_fin or timezone.now()
        return (end - self.created_at).total_seconds()

    def get_reponses_count(self):
        return Reponse.objects.filter(session=self, is_deleted=False).count()

    def complete(self):
        """Marquer la session comme complétée"""
        self.is_completed = True
        self.date_fin = timezone.now()
        self.save()


class Reponse(BaseModel):
    """Modèle Réponse amélioré"""
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name='reponses', verbose_name="Question")
    session = models.ForeignKey(SessionUtilisateur, on_delete=models.CASCADE, related_name='reponses', verbose_name="Session")
    valeur = models.TextField(verbose_name="Valeur")
    statut_utilisateur = models.CharField(max_length=20, choices=Question.STATUT_CHOICES, verbose_name="Statut utilisateur")
    temps_reponse= models.IntegerField(default=0, help_text="Temps en secondes", verbose_name="Temps de réponse")

    class Meta:
        ordering = ['question__ordre']
        verbose_name = "Réponse"
        verbose_name_plural = "Réponses"
        indexes = [
            models.Index(fields=['question', 'statut_utilisateur']),
            models.Index(fields=['session']),
            models.Index(fields=['created_at']),
        ]
        unique_together = ['session', 'question']

    def __str__(self):
        return f"{self.question.contenu[:50]} - {self.valeur[:50]}"
