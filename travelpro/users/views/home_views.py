from django.shortcuts import render
from django.views.generic import TemplateView


class HomeView(TemplateView):
    """
    Vue pour la page d'accueil du site.
    Gérée par l'application users.
    """
    template_name = "home/index.html"
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Vous pouvez ajouter ici des données dynamiques
        # context['services'] = Service.objects.filter(is_active=True)
        # context['testimonials'] = Testimonial.objects.filter(is_active=True)
        
        return context