from django.contrib.auth import login
from django.shortcuts import redirect, render

from .forms import RegisterForm


def home(request):
    return render(request, 'home.html')


def register(request):
    if request.user.is_authenticated:
        return redirect('profile')
    form = RegisterForm(request.POST or None)
    if form.is_valid():
        user = form.save()
        login(request, user)
        return redirect('/profile/')
    return render(request, 'accounts/register.html', {'form': form})
