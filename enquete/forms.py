"""Formulaires pour l'application enquête"""
from django import forms
from django.core.exceptions import ValidationError
from .models import Reponse, Question


class StatutChoiceForm(forms.Form):
    """Formulaire de choix de statut"""
    
    STATUT_CHOICES = [
        ('', '-- Choisissez votre rôle --'),
        ('eleve', '🎓 Élève / Étudiant'),
        ('parent', '👪 Parent d\'élève'),
        ('systeme_educatif', '🏢 Système Éducatif'),
        ('enseignant', '👨‍🏫 Enseignant'),
        ('educateur', '🧑‍🏫 Éducateur'),
        ('proviseur', '👔 Proviseur'),
        ('censeur', '📋 Censeur'),
    ]
    
    statut = forms.ChoiceField(
        choices=STATUT_CHOICES,
        widget=forms.Select(attrs={
            'class': 'form-select',
            'required': 'required'
        }),
        error_messages={
            'required': 'Veuillez choisir un statut.',
            'invalid_choice': 'Statut invalide.'
        }
    )
    
    def clean_statut(self):
        statut = self.cleaned_data.get('statut')
        if not statut:
            raise ValidationError("Veuillez choisir un statut.")
        if statut not in ['eleve', 'parent', 'systeme_educatif']:
            raise ValidationError("Statut invalide.")
        return statut


class QuestionnaireForm(forms.Form):
    """Formulaire dynamique du questionnaire"""
    
    def __init__(self, questions, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        for question in questions:
            field_name = f'question_{question.id}'
            
            if question.type_question == 'oui_non':
                self.fields[field_name] = forms.ChoiceField(
                    label=question.contenu,
                    choices=[('oui', 'Oui'), ('non', 'Non')],
                    widget=forms.RadioSelect(attrs={
                        'class': 'form-radio'
                    }),
                    required=question.est_obligatoire,
                    error_messages={
                        'required': f'{question.contenu} est obligatoire.'
                    }
                )
            
            elif question.type_question == 'qcm':
                choices = [(c.texte, c.texte) for c in question.choix.all()]
                self.fields[field_name] = forms.ChoiceField(
                    label=question.contenu,
                    choices=choices,
                    widget=forms.RadioSelect(attrs={
                        'class': 'form-radio'
                    }),
                    required=question.est_obligatoire,
                    error_messages={
                        'required': f'{question.contenu} est obligatoire.'
                    }
                )
            
            elif question.type_question == 'texte':
                self.fields[field_name] = forms.CharField(
                    label=question.contenu,
                    widget=forms.Textarea(attrs={
                        'class': 'form-textarea',
                        'rows': 4,
                        'placeholder': 'Entrez votre réponse...'
                    }),
                    required=question.est_obligatoire,
                    min_length=3,
                    max_length=1000,
                    error_messages={
                        'required': f'{question.contenu} est obligatoire.',
                        'min_length': 'La réponse doit contenir au moins 3 caractères.',
                        'max_length': 'La réponse ne doit pas dépasser 1000 caractères.'
                    }
                )


class FilterReponseForm(forms.Form):
    """Formulaire de filtrage des réponses"""
    
    STATUT_CHOICES = [
        ('', 'Tous les statuts'),
        ('eleve', 'Élève'),
        ('parent', 'Parent'),
        ('enseignant', 'Enseignant'),
        ('educateur', 'Éducateur'),
        ('proviseur', 'Proviseur'),
        ('censeur', 'Censeur'),
    ]
    
    statut = forms.ChoiceField(
        choices=STATUT_CHOICES,
        required=False,
        widget=forms.Select(attrs={
            'class': 'form-select'
        })
    )
    
    date_debut = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'type': 'date',
            'class': 'form-input'
        })
    )
    
    date_fin = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'type': 'date',
            'class': 'form-input'
        })
    )
    
    def clean(self):
        cleaned_data = super().clean()
        date_debut = cleaned_data.get('date_debut')
        date_fin = cleaned_data.get('date_fin')
        
        if date_debut and date_fin and date_debut > date_fin:
            raise ValidationError("La date de début doit être antérieure à la date de fin.")
        
        return cleaned_data


class ExportForm(forms.Form):
    """Formulaire d'export"""
    
    FORMAT_CHOICES = [
        ('csv', 'CSV'),
        ('json', 'JSON'),
    ]
    
    format_export = forms.ChoiceField(
        choices=FORMAT_CHOICES,
        widget=forms.RadioSelect()
    )
    
    include_details = forms.BooleanField(
        required=False,
        label='Inclure les détails des réponses',
        initial=True
    )
