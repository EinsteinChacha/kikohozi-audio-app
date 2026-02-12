from django.contrib.auth import get_user_model
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.shortcuts import render

@login_required
def profile_view(request):
    return render(request, "profile.html")


def register_view(request):
    User = get_user_model()

    if request.method == "POST":
        username = (request.POST.get("username") or "").strip()
        password = (request.POST.get("password") or "").strip()

        if not username or not password:
            return render(request, "register.html", {"error": "Username and password are required"})

        if User.objects.filter(username=username).exists():
            return render(request, "register.html", {"error": "That username already exists"})

        User.objects.create_user(username=username, password=password)
        return redirect("/accounts/login/")

    return render(request, "register.html")
