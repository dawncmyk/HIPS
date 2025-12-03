# AdminSide\views.py
from django.shortcuts import render, redirect
from django.http import HttpResponse
from django.contrib.auth.decorators import login_required
from django.contrib.auth import authenticate, login as auth_login
from django.contrib import messages


import json
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.shortcuts import get_object_or_404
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

@login_required
def get_all_claims(request):
    """Get all claims for admin"""
    if not request.user.is_staff:
        return JsonResponse({'success': False, 'message': 'Access denied'})
    
    claims = Claim.objects.all().select_related('user').order_by('-submitted_at')
    
    claims_data = []
    for claim in claims:
        claims_data.append({
            'id': claim.id,
            'reference': f"CLAIM-{claim.id:04d}",
            'user_name': claim.user.get_full_name() or claim.user.username,
            'user_email': claim.user.email,
            'service_type': claim.service_type,
            'date_of_service': claim.date_of_service.strftime('%Y-%m-%d'),
            'facility_name': claim.facility_name,
            'doctor_name': claim.doctor_name or '',
            'reason': claim.reason,
            'diagnosis': claim.diagnosis,
            'status': claim.status,
            'amount': str(claim.amount) if claim.amount else None,
            'rejection_note': claim.rejection_note or '',
            'loa_pdf_url': f'/media/claims/loa_pdfs/LOA_CLAIM-{claim.id:04d}.pdf' if claim.status == 'approved' else None,
            'submitted_at': claim.submitted_at.strftime('%Y-%m-%d %H:%M')
        })
    
    return JsonResponse({'success': True, 'claims': claims_data})

@csrf_exempt
@login_required
def approve_claim(request):
    """Approve a claim"""
    if not request.user.is_staff:
        return JsonResponse({'success': False, 'message': 'Access denied'})
    
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            claim_id = data.get('claim_id')
            amount = data.get('amount')
            notes = data.get('notes', '')
            
            claim = get_object_or_404(Claim, id=claim_id)
            claim.status = 'approved'
            claim.amount = amount
            claim.approved_by = request.user
            claim.save()
            
            # Here you would generate and save the PDF
            # For now, we'll just return success
            
            return JsonResponse({'success': True, 'message': 'Claim approved'})
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)})
    
    return JsonResponse({'success': False, 'message': 'Invalid request'})

@csrf_exempt
@login_required
def reject_claim(request):
    """Reject a claim"""
    if not request.user.is_staff:
        return JsonResponse({'success': False, 'message': 'Access denied'})
    
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            claim_id = data.get('claim_id')
            reason = data.get('reason')
            
            claim = get_object_or_404(Claim, id=claim_id)
            claim.status = 'rejected'
            claim.rejection_note = reason
            claim.save()
            
            return JsonResponse({'success': True, 'message': 'Claim rejected'})
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)})
    
    return JsonResponse({'success': False, 'message': 'Invalid request'})