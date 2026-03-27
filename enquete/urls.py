from django.urls import path
from . import views

urlpatterns = [
    path('', views.accueil, name='accueil'),
    path('choix-role/', views.choix_role_systeme, name='choix_role_systeme'),
    path('questionnaire/', views.questionnaire, name='questionnaire'),
    path('confirmation/', views.confirmation, name='confirmation'),
    path('statistiques/', views.statistiques, name='statistiques'),
    path('export/reponses/', views.export_reponses_csv, name='export_reponses'),
    path('api/stats/', views.statistiques_json, name='api_stats'),
]