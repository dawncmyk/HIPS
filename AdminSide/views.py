# AdminSide\views.py
from django.shortcuts import render, redirect
from django.http import HttpResponse
from django.contrib.auth.decorators import login_required
from django.contrib.auth import authenticate, login as auth_login
from django.contrib import messages
from Client.models import *

def home(request):
    return HttpResponse("Hello from my Admin!")

def login(request):
    # If user is already authenticated and is staff, redirect to dashboard
    if request.user.is_authenticated and request.user.is_staff:
        return redirect('adminside_dashboard')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        # Authenticate user
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            # Check if user is staff/admin
            if user.is_staff:
                # Login the user
                auth_login(request, user)
                messages.success(request, 'Login successful!')
                return redirect('adminside_dashboard')
            else:
                messages.error(request, 'Access denied. Admin privileges required.')
        else:
            messages.error(request, 'Invalid username or password.')
    
    return render(request, 'adminside/adminside_login.html')

@login_required
def adminside_dashboard(request):
    # Check if user is staff
    if not request.user.is_staff:
        messages.error(request, 'Access denied. Admin privileges required.')
        return redirect('adminside_login')
    
    user = request.user
    profile = request.user.userprofile

    return render(request, "adminside/adminside_dashboard.html", {
        "active_page": "adminside_dashboard",
        "user": user,
        "profile": profile
    })

@login_required
def adminside_claims(request):
    # Check if user is staff
    if not request.user.is_staff:
        messages.error(request, 'Access denied. Admin privileges required.')
        return redirect('adminside_login')
    
    user = request.user
    profile = request.user.userprofile

    return render(request, "adminside/adminside_claims.html", {
        "active_page": "adminside_claims",
        "user": user,
        "profile": profile
    })

@login_required
def adminside_payment(request):
    # Check if user is staff
    if not request.user.is_staff:
        messages.error(request, 'Access denied. Admin privileges required.')
        return redirect('adminside_login')
    
    user = request.user
    profile = request.user.userprofile

    return render(request, "adminside/adminside_payment.html", {
        "active_page": "adminside_payment",
        "user": user,
        "profile": profile
    })

@login_required
def adminside_plans(request):
    # Check if user is staff
    if not request.user.is_staff:
        messages.error(request, 'Access denied. Admin privileges required.')
        return redirect('adminside_login')
    
    user = request.user
    profile = request.user.userprofile

    return render(request, "adminside/adminside_plans.html", {
        "active_page": "adminside_plans",
        "user": user,
        "profile": profile
    })

@login_required
def adminside_reports(request):
    # Check if user is staff
    if not request.user.is_staff:
        messages.error(request, 'Access denied. Admin privileges required.')
        return redirect('adminside_login')
    
    user = request.user
    profile = request.user.userprofile

    return render(request, "adminside/adminside_reports.html", {
        "active_page": "adminside_reports",
        "user": user,
        "profile": profile
    })

@login_required
def adminside_usermanage(request):
    # Check if user is staff
    if not request.user.is_staff:
        messages.error(request, 'Access denied. Admin privileges required.')
        return redirect('adminside_login')
    
    user = request.user
    profile = request.user.userprofile

    return render(request, "adminside/adminside_usermanage.html", {
        "active_page": "adminside_usermanage",
        "user": user,
        "profile": profile
    })