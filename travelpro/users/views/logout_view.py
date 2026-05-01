"""
travelpro/users/views/logout_view.py
"""
from django.contrib import messages
from django.contrib.auth import logout
from django.shortcuts import redirect
from django.views import View


class LogoutView(View):
    """
    Déconnecte l'utilisateur et redirige vers la home page.
    Le logout ne s'effectue que via POST (sécurité CSRF).
    """

    def post(self, request):
        logout(request)
        messages.info(request, "Vous avez été déconnecté.")
        return redirect("users:home")

    def get(self, request):
        # GET non autorisé pour le logout — simple redirection
        return redirect("users:home")