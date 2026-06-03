from django.shortcuts import render, redirect
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages

# Create your views here.
def signup_view(request):
    if request.method == 'POST':      
        name = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        cpassword = request.POST.get('confirm_password')
        
        if password == cpassword:
            if User.objects.filter(username=name).exists():
                messages.error(request, 'Username already exists')
                return render(request, 'login_signup/signup.html')
            if User.objects.filter(email=email).exists():
                messages.error(request, 'Email already exists')
                return render(request, 'login_signup/signup.html')
            
            user = User.objects.create_user(username=name, email=email, password=password)
            user.save()
            messages.success(request, 'User created successfully. Please log in.')
            return redirect('login')
        else:
            messages.error(request, 'Passwords do not match')
    return render(request, 'login_signup/signup.html')

def login_view(request):
    next_url = request.GET.get('next', '').strip()
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        next_url = request.POST.get('next', '').strip()

        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            if user.is_staff:
                return redirect('owner_dashboard')
            if next_url and next_url.startswith('/'):
                return redirect(next_url)
            return redirect('home')
        else:
            messages.error(request, 'Invalid username or password')
    return render(request, 'login_signup/login.html', {'next': next_url})

def logout_view(request):
    logout(request)
    return redirect('login')
            