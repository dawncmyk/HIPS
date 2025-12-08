from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponse, JsonResponse
from django.contrib.auth.decorators import login_required
from django.contrib.auth import authenticate, login as auth_login
from django.contrib import messages
import json
from django.views.decorators.csrf import csrf_exempt
from Client.models import *
from datetime import datetime, timedelta, date
from django.utils import timezone
from django.db.models import Count, Sum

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
    
    # Get Pending Applications (UserProfile with pending approval)
    pending_applications = UserProfile.objects.filter(
        submitted_for_approval=True,
        approval_status='pending'
    )
    pending_applications_count = pending_applications.count()
    
    # Count applications that need more info
    # For now, we'll count profiles with less than 80% completion as "need more info"
    pending_applications_needs_info = UserProfile.objects.filter(
        submitted_for_approval=True,
        approval_status='pending',
        profile_completion_percentage__lt=80
    ).count()
    
    # FIXED for PostgreSQL: Get Active Clients (distinct users with insurance plans)
    # Using values().distinct().count() is PostgreSQL-safe
    active_clients_count = InsurancePlanUser.objects.values('user').distinct().count()
    
    # Get LOA Requests (Claims)
    today = timezone.now()
    first_day_of_month = today.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    
    # Pending LOA requests
    pending_loa_count = Claim.objects.filter(status='pending').count()
    
    # LOA requests approved this month
    approved_this_month_count = Claim.objects.filter(
        status='approved',
        updated_at__gte=first_day_of_month
    ).count()
    
    # Recent Applications (last 3 pending/approved profiles)
    recent_applications = UserProfile.objects.filter(
        submitted_for_approval=True
    ).order_by('-created_at')[:3]
    
    # Recent LOA Requests (last 3 claims)
    recent_loa_requests = Claim.objects.all().order_by('-submitted_at')[:3]
    
    context = {
        "active_page": "adminside_dashboard",
        "user": user,
        "profile": profile,
        "pending_applications_count": pending_applications_count,
        "pending_applications_needs_info": pending_applications_needs_info,
        "active_clients_count": active_clients_count,
        "pending_loa_count": pending_loa_count,
        "approved_this_month_count": approved_this_month_count,
        "recent_applications": recent_applications,
        "recent_loa_requests": recent_loa_requests,
    }
    
    return render(request, "adminside/adminside_dashboard.html", context)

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
def adminside_plans(request):
    # Check if user is staff
    if not request.user.is_staff:
        messages.error(request, 'Access denied. Admin privileges required.')
        return redirect('adminside_login')
    
    user = request.user
    profile = request.user.userprofile
    
    # Get all insurance plans
    plans = InsurancePlan.objects.all().order_by('-featured', 'price')
    total_plans = plans.count()
    
    # Count active plans (you might want to add an 'active' field to your model)
    active_plans_count = total_plans  # For now, all plans are active
    
    # Get total subscribers across all plans
    total_subscribers = InsurancePlanUser.objects.count()

    return render(request, "adminside/adminside_plans.html", {
        "active_page": "adminside_plans",
        "user": user,
        "profile": profile,
        "plans": plans,
        "total_plans": total_plans,
        "active_plans_count": active_plans_count,
        "total_subscribers": total_subscribers,
    })



@login_required
def adminside_usermanage(request):
    # Check if user is staff
    if not request.user.is_staff:
        messages.error(request, 'Access denied. Admin privileges required.')
        return redirect('adminside_login')
    
    user = request.user
    profile = request.user.userprofile
    
    # Get all users with their profiles
    users = User.objects.all().select_related('userprofile').order_by('-date_joined')
    
    # FIXED: Get user statistics based on approval_status
    total_users = users.count()
    
    # Count users by approval_status using UserProfile
    users_with_profiles = UserProfile.objects.all()
    
    # Get counts for each status
    pending_approval_count = users_with_profiles.filter(
        approval_status='pending'
    ).count()
    
    approved_users_count = users_with_profiles.filter(
        approval_status='approved'
    ).count()
    
    rejected_users_count = users_with_profiles.filter(
        approval_status='rejected'
    ).count()
    
    # Info requested count - users with pending status and incomplete profiles
    info_requested_count = users_with_profiles.filter(
        approval_status='pending',
        profile_completion_percentage__lt=80
    ).count()
    
    # Active users should be approved users with active accounts
    active_users_count = users.filter(
        is_active=True,
        userprofile__approval_status='approved'
    ).count()

    return render(request, "adminside/adminside_usermanage.html", {
        "active_page": "adminside_usermanage",
        "user": user,
        "profile": profile,
        "users": users,
        "total_users": total_users,
        "active_users": active_users_count,
        "pending_approval": pending_approval_count,
        "approved_users": approved_users_count,
        "rejected_users": rejected_users_count,
        "info_requested": info_requested_count,
    })

@login_required
def user_application_detail(request, user_id):
    """Detailed application review page with 6 cards"""
    if not request.user.is_staff:
        messages.error(request, 'Access denied. Admin privileges required.')
        return redirect('adminside_login')
    
    user = get_object_or_404(User, id=user_id)
    profile = get_object_or_404(UserProfile, user=user)
    
    # Calculate age if date of birth exists
    age = None
    if profile.date_of_birth:
        today = date.today()
        age = today.year - profile.date_of_birth.year - ((today.month, today.day) < (profile.date_of_birth.month, profile.date_of_birth.day))
    
    # Get display values for choices
    gender_display = profile.get_gender_display()
    civil_status_display = profile.get_civil_status_display()
    smoking_habits_display = profile.get_smoking_habits_display()
    alcohol_consumption_display = profile.get_alcohol_consumption_display()
    beneficiary_relationship_display = profile.get_beneficiary_relationship_display()
    
    # Format pre-existing conditions
    pre_existing_conditions_display = "None"
    if profile.pre_existing_conditions:
        if isinstance(profile.pre_existing_conditions, list):
            conditions = []
            for condition in profile.pre_existing_conditions:
                if condition == 'other':
                    if profile.other_condition:
                        conditions.append(profile.other_condition)
                    else:
                        conditions.append('Other')
                else:
                    conditions.append(condition.capitalize())
            pre_existing_conditions_display = ", ".join(conditions)
    
    context = {
        'user': user,
        'profile': profile,
        'age': age,
        'gender_display': gender_display,
        'civil_status_display': civil_status_display,
        'smoking_habits_display': smoking_habits_display,
        'alcohol_consumption_display': alcohol_consumption_display,
        'beneficiary_relationship_display': beneficiary_relationship_display,
        'pre_existing_conditions_display': pre_existing_conditions_display,
    }
    
    return render(request, 'adminside/adminside_userapplicationdetail.html', context)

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

@csrf_exempt
@login_required
def create_plan(request):
    """Create a new insurance plan"""
    if not request.user.is_staff:
        return JsonResponse({'success': False, 'message': 'Access denied'})
    
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            
            plan = InsurancePlan.objects.create(
                name=data.get('name'),
                description=data.get('description', ''),
                badge=data.get('badge', ''),
                featured=data.get('featured', False),
                price=data.get('price'),
                period=data.get('period', 'monthly'),
                maximum_coverage=data.get('maximum_coverage'),
                benefits=data.get('benefits', []),
                extra_benefit_count=data.get('extra_benefit_count', 0)
            )
            
            return JsonResponse({'success': True, 'message': 'Plan created successfully', 'plan_id': plan.id})
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)})
    
    return JsonResponse({'success': False, 'message': 'Invalid request'})

@csrf_exempt
@login_required
def update_plan(request, plan_id):
    """Update an existing insurance plan"""
    if not request.user.is_staff:
        return JsonResponse({'success': False, 'message': 'Access denied'})
    
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            plan = get_object_or_404(InsurancePlan, id=plan_id)
            
            plan.name = data.get('name', plan.name)
            plan.description = data.get('description', plan.description)
            plan.badge = data.get('badge', plan.badge)
            plan.featured = data.get('featured', plan.featured)
            plan.price = data.get('price', plan.price)
            plan.period = data.get('period', plan.period)
            plan.maximum_coverage = data.get('maximum_coverage', plan.maximum_coverage)
            plan.benefits = data.get('benefits', plan.benefits)
            plan.extra_benefit_count = data.get('extra_benefit_count', plan.extra_benefit_count)
            
            plan.save()
            
            return JsonResponse({'success': True, 'message': 'Plan updated successfully'})
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)})
    
    return JsonResponse({'success': False, 'message': 'Invalid request'})

@csrf_exempt
@login_required
def delete_plan(request, plan_id):
    """Delete an insurance plan"""
    if not request.user.is_staff:
        return JsonResponse({'success': False, 'message': 'Access denied'})
    
    if request.method == 'DELETE':
        try:
            plan = get_object_or_404(InsurancePlan, id=plan_id)
            
            # Check if plan has subscribers
            if InsurancePlanUser.objects.filter(insurance_plan=plan).exists():
                return JsonResponse({
                    'success': False, 
                    'message': 'Cannot delete plan with active subscribers. Remove subscribers first.'
                })
            
            plan.delete()
            
            return JsonResponse({'success': True, 'message': 'Plan deleted successfully'})
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)})
    
    return JsonResponse({'success': False, 'message': 'Invalid request'})

@login_required
def get_plan_subscribers(request, plan_id):
    """Get all subscribers for a specific plan"""
    if not request.user.is_staff:
        return JsonResponse({'success': False, 'message': 'Access denied'})
    
    try:
        plan = get_object_or_404(InsurancePlan, id=plan_id)
        subscribers = InsurancePlanUser.objects.filter(insurance_plan=plan).select_related('user')
        
        subscribers_data = []
        for subscription in subscribers:
            user_profile = subscription.user.userprofile
            
            subscribers_data.append({
                'user_id': subscription.user.id,
                'username': subscription.user.username,
                'full_name': subscription.user.get_full_name() or subscription.user.username,
                'email': subscription.user.email,
                'date_joined': subscription.user.date_joined.strftime('%Y-%m-%d'),
                'subscription_date': subscription.date_added.strftime('%Y-%m-%d'),
                'profile_status': user_profile.approval_status if hasattr(user_profile, 'approval_status') else 'unknown'
            })
        
        return JsonResponse({
            'success': True, 
            'plan_name': plan.name,
            'subscribers': subscribers_data,
            'total_subscribers': len(subscribers_data)
        })
    except Exception as e:
        return JsonResponse({'success': False, 'message': str(e)})

@login_required
def get_user_profiles(request):
    """Get all user profiles for user management"""
    if not request.user.is_staff:
        return JsonResponse({'success': False, 'message': 'Access denied'})
    
    try:
        profiles = UserProfile.objects.select_related('user').order_by('-created_at')
        
        profiles_data = []
        for profile in profiles:
            profiles_data.append({
                'user_id': profile.user.id,
                'username': profile.user.username,
                'full_name': profile.user.get_full_name() or profile.user.username,
                'email': profile.user.email,
                'date_joined': profile.user.date_joined.strftime('%Y-%m-%d'),
                'profile_completion': profile.profile_completion_percentage,
                'approval_status': profile.approval_status,
                'submitted_for_approval': profile.submitted_for_approval,
                'created_at': profile.created_at.strftime('%Y-%m-%d %H:%M'),
                'is_active': profile.user.is_active
            })
        
        return JsonResponse({'success': True, 'profiles': profiles_data})
    except Exception as e:
        return JsonResponse({'success': False, 'message': str(e)})

@csrf_exempt
@login_required
def update_user_status(request, user_id):
    """Update user approval status"""
    if not request.user.is_staff:
        return JsonResponse({'success': False, 'message': 'Access denied'})
    
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            status = data.get('status')
            notes = data.get('notes', '')
            
            user = get_object_or_404(User, id=user_id)
            profile = get_object_or_404(UserProfile, user=user)
            
            if status in ['approved', 'rejected', 'pending']:
                profile.approval_status = status
                profile.save()
                
                # You might want to send email notification here
                
                return JsonResponse({'success': True, 'message': f'User status updated to {status}'})
            else:
                return JsonResponse({'success': False, 'message': 'Invalid status'})
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)})
    
    return JsonResponse({'success': False, 'message': 'Invalid request'})

@csrf_exempt
@login_required
def update_application_status(request, user_id):
    """Update application status (approve, reject, request info)"""
    if not request.user.is_staff:
        return JsonResponse({'success': False, 'message': 'Access denied'})
    
    if request.method == 'POST':
        try:
            user = get_object_or_404(User, id=user_id)
            profile = get_object_or_404(UserProfile, user=user)
            
            status = request.POST.get('status')
            notes = request.POST.get('notes', '')
            
            if status in ['approved', 'rejected', 'info_requested']:
                if status == 'approved':
                    profile.approval_status = 'approved'
                    # You might want to send approval email here
                elif status == 'rejected':
                    profile.approval_status = 'rejected'
                    # Store rejection reason if you have a field for it
                elif status == 'info_requested':
                    profile.approval_status = 'pending'
                    # You might want to store the info request separately
                
                # Add admin notes if you have a field for it
                profile.updated_at = datetime.now()
                profile.save()
                
                return JsonResponse({'success': True, 'message': f'Status updated to {status}'})
            else:
                return JsonResponse({'success': False, 'message': 'Invalid status'})
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)})
    
    return JsonResponse({'success': False, 'message': 'Invalid request'})

@login_required
def get_dashboard_stats(request):
    """Get dashboard statistics for AJAX requests"""
    if not request.user.is_staff:
        return JsonResponse({'success': False, 'message': 'Access denied'})
    
    try:
        # Calculate stats
        pending_applications = UserProfile.objects.filter(
            submitted_for_approval=True,
            approval_status='pending'
        ).count()
        
        # FIXED for PostgreSQL: Use values().distinct().count()
        active_clients = InsurancePlanUser.objects.values('user').distinct().count()
        
        pending_loa = Claim.objects.filter(status='pending').count()
        
        today = timezone.now()
        first_day_of_month = today.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        approved_this_month = Claim.objects.filter(
            status='approved',
            updated_at__gte=first_day_of_month
        ).count()
        
        # Recent data
        recent_applications = UserProfile.objects.filter(
            submitted_for_approval=True
        ).order_by('-created_at')[:5]
        
        recent_loa_requests = Claim.objects.all().order_by('-submitted_at')[:5]
        
        # Format recent applications
        applications_data = []
        for app in recent_applications:
            applications_data.append({
                'name': app.user.get_full_name() or app.user.username,
                'time': app.created_at.strftime('%b %d, %I:%M %p'),
                'status': app.approval_status
            })
        
        # Format recent LOA requests
        loa_data = []
        for claim in recent_loa_requests:
            loa_data.append({
                'name': claim.user.get_full_name() or claim.user.username,
                'service_type': claim.service_type,
                'time': claim.submitted_at.strftime('%b %d, %I:%M %p'),
                'status': claim.status
            })
        
        return JsonResponse({
            'success': True,
            'stats': {
                'pending_applications': pending_applications,
                'active_clients': active_clients,
                'pending_loa': pending_loa,
                'approved_this_month': approved_this_month
            },
            'recent_applications': applications_data,
            'recent_loa_requests': loa_data
        })
    except Exception as e:
        return JsonResponse({'success': False, 'message': str(e)})

# Additional view for approving/rejecting user profiles
@csrf_exempt
@login_required
def approve_user_profile(request, profile_id):
    """Approve a user profile"""
    if not request.user.is_staff:
        return JsonResponse({'success': False, 'message': 'Access denied'})
    
    if request.method == 'POST':
        try:
            profile = get_object_or_404(UserProfile, id=profile_id)
            profile.approval_status = 'approved'
            profile.save()
            
            return JsonResponse({'success': True, 'message': 'User profile approved'})
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)})
    
    return JsonResponse({'success': False, 'message': 'Invalid request'})

@csrf_exempt
@login_required
def reject_user_profile(request, profile_id):
    """Reject a user profile"""
    if not request.user.is_staff:
        return JsonResponse({'success': False, 'message': 'Access denied'})
    
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            reason = data.get('reason', '')
            
            profile = get_object_or_404(UserProfile, id=profile_id)
            profile.approval_status = 'rejected'
            profile.save()
            
            return JsonResponse({'success': True, 'message': 'User profile rejected'})
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)})
    
    return JsonResponse({'success': False, 'message': 'Invalid request'})

# View for getting claim statistics
@login_required
def get_claim_statistics(request):
    """Get claim statistics for reports"""
    if not request.user.is_staff:
        return JsonResponse({'success': False, 'message': 'Access denied'})
    
    try:
        today = timezone.now()
        thirty_days_ago = today - timedelta(days=30)
        
        # Get claims by status
        pending_claims = Claim.objects.filter(status='pending').count()
        approved_claims = Claim.objects.filter(status='approved').count()
        rejected_claims = Claim.objects.filter(status='rejected').count()
        total_claims = Claim.objects.count()
        
        # Get claims from last 30 days
        recent_claims = Claim.objects.filter(
            submitted_at__gte=thirty_days_ago
        ).count()
        
        # Get total approved amount
        total_approved_amount = Claim.objects.filter(
            status='approved'
        ).aggregate(total=Sum('amount'))['total'] or 0
        
        return JsonResponse({
            'success': True,
            'statistics': {
                'pending_claims': pending_claims,
                'approved_claims': approved_claims,
                'rejected_claims': rejected_claims,
                'total_claims': total_claims,
                'recent_claims': recent_claims,
                'total_approved_amount': float(total_approved_amount)
            }
        })
    except Exception as e:
        return JsonResponse({'success': False, 'message': str(e)})

# FIXED: Get all users with proper filtering
@login_required
def get_all_users(request):
    """Get all users for admin management"""
    if not request.user.is_staff:
        return JsonResponse({'success': False, 'message': 'Access denied'})
    
    try:
        users = User.objects.all().select_related('userprofile').order_by('-date_joined')
        
        users_data = []
        for user in users:
            profile = user.userprofile
            
            # Determine display status
            status_display = profile.approval_status
            if profile.approval_status == 'pending' and profile.profile_completion_percentage < 80:
                status_display = 'info'
            
            users_data.append({
                'user_id': user.id,
                'username': user.username,
                'full_name': user.get_full_name() or user.username,
                'email': user.email,
                'date_joined': user.date_joined.strftime('%Y-%m-%d %H:%M'),
                'profile_completion': profile.profile_completion_percentage,
                'approval_status': profile.approval_status,
                'status_display': status_display,
                'submitted_for_approval': profile.submitted_for_approval,
                'is_active': user.is_active
            })
        
        return JsonResponse({'success': True, 'users': users_data})
    except Exception as e:
        return JsonResponse({'success': False, 'message': str(e)})

# FIXED: Get user details for review modal
@login_required
def get_user_details(request, user_id):
    """Get detailed user information for review"""
    if not request.user.is_staff:
        return JsonResponse({'success': False, 'message': 'Access denied'})
    
    try:
        user = get_object_or_404(User, id=user_id)
        profile = get_object_or_404(UserProfile, user=user)
        
        # Get user's insurance plan if exists
        insurance_plan = None
        try:
            user_plan = InsurancePlanUser.objects.filter(user=user).first()
            if user_plan:
                insurance_plan = {
                    'name': user_plan.insurance_plan.name,
                    'price': str(user_plan.insurance_plan.price),
                    'period': user_plan.insurance_plan.period,
                    'coverage': str(user_plan.insurance_plan.maximum_coverage)
                }
        except InsurancePlanUser.DoesNotExist:
            pass
        
        user_data = {
            'user_id': user.id,
            'username': user.username,
            'full_name': user.get_full_name() or user.username,
            'email': user.email,
            'date_joined': user.date_joined.strftime('%Y-%m-%d %H:%M'),
            'last_login': user.last_login.strftime('%Y-%m-%d %H:%M') if user.last_login else 'Never',
            'is_active': user.is_active,
            'is_staff': user.is_staff,
            
            'profile': {
                'completion_percentage': profile.profile_completion_percentage,
                'approval_status': profile.approval_status,
                'submitted_for_approval': profile.submitted_for_approval,
                'created_at': profile.created_at.strftime('%Y-%m-%d %H:%M'),
                'updated_at': profile.updated_at.strftime('%Y-%m-%d %H:%M'),
                'date_of_birth': profile.date_of_birth.strftime('%Y-%m-%d') if profile.date_of_birth else 'Not set',
                'gender': profile.gender or 'Not set',
                'civil_status': profile.civil_status or 'Not set',
                'nationality': profile.nationality or 'Not set',
                'occupation': profile.occupation or 'Not set',
            },
            
            'insurance_plan': insurance_plan
        }
        
        return JsonResponse({'success': True, 'user': user_data})
    except Exception as e:
        return JsonResponse({'success': False, 'message': str(e)})