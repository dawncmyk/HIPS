
# Client\views.py
from django.shortcuts import render, redirect, get_object_or_404
from django.core.mail import send_mail
from django.contrib import messages
from django.contrib.auth.models import User
from django.contrib.auth import login, authenticate
from django.conf import settings

from .models import *
from .forms import ClientRegisterForm

from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
import json
import numpy as np

from .decorators import profile_completion_required
from datetime import datetime

from django.template.loader import render_to_string
from django.utils import timezone

from django.db.models import Q

def home(request):
    return render(request, 'client/home.html')


def client_login(request):
    return render(request, 'client/client_login.html')


@csrf_exempt
def password_login(request):
    """Handle password-based login"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            email = data.get('email')
            password = data.get('password')
            
            if not email or not password:
                return JsonResponse({
                    'success': False,
                    'message': 'Email and password are required'
                })
            
            # Authenticate user
            user = authenticate(request, username=email, password=password)
            
            if user is not None:
                if user.is_active:
                    login(request, user)
                    
                    # Check if user has personal information
                    redirect_url = get_redirect_url_based_on_profile(user)
                    
                    return JsonResponse({
                        'success': True,
                        'message': 'Login successful',
                        'redirect': redirect_url
                    })
                else:
                    return JsonResponse({
                        'success': False,
                        'message': 'Your account is not activated. Please verify your email.'
                    })
            else:
                return JsonResponse({
                    'success': False,
                    'message': 'Invalid email or password'
                })
                
        except json.JSONDecodeError:
            return JsonResponse({
                'success': False,
                'message': 'Invalid request data'
            })
        except Exception as e:
            return JsonResponse({
                'success': False,
                'message': f'An error occurred: {str(e)}'
            })
    
    return JsonResponse({
        'success': False,
        'message': 'Invalid request method'
    })


@csrf_exempt
def face_login(request):
    """Handle face recognition-based login"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            
            if 'embedding' not in data:
                return JsonResponse({
                    'success': False,
                    'message': 'No face embedding provided'
                })
            
            input_embedding = np.array(data['embedding'])
            
            # Validate embedding
            if len(input_embedding) != 128:
                return JsonResponse({
                    'success': False,
                    'message': f'Invalid embedding size: {len(input_embedding)}'
                })
            
            # Find matching user by comparing embeddings
            best_match = None
            lowest_distance = float('inf')
            MATCH_THRESHOLD = 0.6  # Adjust this value based on testing
            
            # Get all users with face embeddings
            profiles = UserProfile.objects.filter(face_embedding__isnull=False).exclude(face_embedding=[])
            
            for profile in profiles:
                if profile.face_embedding and len(profile.face_embedding) == 128:
                    stored_embedding = np.array(profile.face_embedding)
                    
                    # Calculate Euclidean distance
                    distance = np.linalg.norm(input_embedding - stored_embedding)
                    
                    print(f"Comparing with user {profile.user.username}: distance = {distance}")
                    
                    if distance < lowest_distance:
                        lowest_distance = distance
                        best_match = profile.user
            
            print(f"Best match distance: {lowest_distance}, threshold: {MATCH_THRESHOLD}")
            
            if best_match and lowest_distance < MATCH_THRESHOLD:
                if best_match.is_active:
                    login(request, best_match, backend='django.contrib.auth.backends.ModelBackend')
                    
                    # Check if user has personal information
                    redirect_url = get_redirect_url_based_on_profile(best_match)
                    
                    # return JsonResponse({
                    #     'success': True,
                    #     'message': f'Welcome back, {best_match.email}!',
                    #     'redirect': redirect_url
                    # })
                    return JsonResponse({
                        'success': True,
                        'message': f'Welcome back, {best_match.get_full_name() or best_match.email}!',
                        'redirect': redirect_url
                    })
                else:
                    return JsonResponse({
                        'success': False,
                        'message': 'Your account is not activated.'
                    })
            else:
                return JsonResponse({
                    'success': False,
                    'message': 'Face not recognized. Please try again or use password login.'
                })
                
        except json.JSONDecodeError:
            return JsonResponse({
                'success': False,
                'message': 'Invalid request data'
            })
        except Exception as e:
            print(f"Face login error: {str(e)}")
            import traceback
            traceback.print_exc()
            return JsonResponse({
                'success': False,
                'message': f'An error occurred: {str(e)}'
            })
    
    return JsonResponse({
        'success': False,
        'message': 'Invalid request method'
    })


from django.urls import reverse
from .models import UserProfile

def get_redirect_url_based_on_profile(user):
    """
    Helper function to determine where to redirect user after login
    based on their profile completion status
    """
    try:
        profile = user.userprofile

        # Check if profile is marked as complete
        if profile.is_profile_complete:
            return reverse('client_dashboard')

        # Check specific required fields
        has_essential_info = (
            profile.date_of_birth is not None and
            profile.gender and
            profile.civil_status and
            profile.street_address and
            profile.barangay and
            profile.city_municipality and
            profile.province
        )

        if has_essential_info:
            return reverse('client_dashboard')
        else:
            return reverse('client_personalinfo')

    except UserProfile.DoesNotExist:
        # If profile doesn't exist, redirect to personal info page
        return reverse('client_personalinfo')
    except AttributeError:
        # If any attribute error occurs
        return reverse('client_personalinfo')
    
@login_required
def client_profile(request):
    user = request.user
    profile = request.user.userprofile

    return render(request, "client/client_profile.html", {
        "active_page": "client_profile",
        "user": user,
        "profile": profile
    })



# Add a simple redirect view for testing
def login_redirect(request):
    """
    Simple redirect view after login - calls the same logic
    """
    if request.user.is_authenticated:
        redirect_url = get_redirect_url_based_on_profile(request.user)
        return redirect(redirect_url)
    return redirect('client_login')


# Alternatively, you can also add this to your settings.py for Django's built-in login redirect:
# LOGIN_REDIRECT_URL = '/login-redirect/'


def client_register(request):
    if request.method == "POST":
        form = ClientRegisterForm(request.POST)

        if form.is_valid():
            user = form.save()

            # Create verification code
            code = EmailVerification.generate_code()
            EmailVerification.objects.create(user=user, code=code)

            # Send verification email
            try:
                send_mail(
                    "Your Medisure Verification Code",
                    f"Your verification code is: {code}",
                    settings.EMAIL_HOST_USER,
                    [user.email],
                    fail_silently=False,
                )
                messages.success(request, "Registration successful! Check your email for verification code.")
            except Exception as e:
                print(f"Email sending error: {e}")
                messages.warning(request, "Account created but email failed to send. Please contact support.")

            return redirect("verify_email", user_id=user.id)

    else:
        form = ClientRegisterForm()

    return render(request, "client/client_register.html", {"form": form})


def verify_email(request, user_id):
    user = get_object_or_404(User, id=user_id)
    verification = EmailVerification.objects.filter(user=user).last()

    if request.method == "POST":
        entered_code = request.POST.get("code")

        if verification and verification.code == entered_code:
            verification.is_verified = True
            verification.save()
            
            # Activate the user account
            user.is_active = True
            user.save()

            # Log the user in automatically
            login(request, user, backend='django.contrib.auth.backends.ModelBackend')
            
            messages.success(request, "Your email has been verified!")
            return redirect("setup_facerecog")
        
        messages.error(request, "Invalid verification code. Please try again.")

    return render(request, "client/verify_email.html", {"user": user})


def resend_code(request, user_id):
    user = get_object_or_404(User, id=user_id)

    # Create new code
    new_code = EmailVerification.generate_code()
    EmailVerification.objects.create(user=user, code=new_code)

    # Send email
    try:
        send_mail(
            "Your New Medisure Verification Code",
            f"Your verification code is: {new_code}",
            settings.EMAIL_HOST_USER,
            [user.email],
            fail_silently=False,
        )
        messages.success(request, "A new verification code has been sent to your email.")
    except Exception as e:
        print(f"Email sending error: {e}")
        messages.error(request, "Failed to send verification code. Please try again.")

    return redirect("verify_email", user_id=user_id)


@login_required
@csrf_exempt
def save_face(request):
    """
    Save face embedding (128-dimensional vector) for face recognition.
    """
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            
            # Extract face embedding
            if 'embedding' not in data:
                return JsonResponse({
                    'success': False, 
                    'message': 'No face embedding provided'
                })
            
            embedding = data['embedding']
            
            # Validate embedding
            if not isinstance(embedding, list):
                return JsonResponse({
                    'success': False, 
                    'message': 'Invalid embedding format - must be an array'
                })
            
            if len(embedding) != 128:
                return JsonResponse({
                    'success': False, 
                    'message': f'Invalid embedding size - expected 128 dimensions, got {len(embedding)}'
                })
            
            # Validate that all values are numbers
            if not all(isinstance(x, (int, float)) for x in embedding):
                return JsonResponse({
                    'success': False, 
                    'message': 'Invalid embedding data - must contain only numbers'
                })
            
            print(f"Received face embedding for user: {request.user.username}")
            print(f"Embedding dimensions: {len(embedding)}")
            print(f"First 5 values: {embedding[:5]}")
            
            # Update or create user profile
            profile, created = UserProfile.objects.get_or_create(user=request.user)
            profile.face_embedding = embedding
            profile.save()
            
            action = "created" if created else "updated"
            print(f"Profile {action} with face embedding for: {request.user.username}")
            
            return JsonResponse({
                'success': True, 
                'message': 'Face embedding saved successfully',
                'embedding_size': len(embedding)
            })
            
        except json.JSONDecodeError as e:
            print(f"JSON decode error: {e}")
            return JsonResponse({
                'success': False, 
                'message': 'Invalid JSON data'
            })
        except Exception as e:
            print(f"Error saving face embedding: {str(e)}")
            import traceback
            traceback.print_exc()
            return JsonResponse({
                'success': False, 
                'message': f'Server error: {str(e)}'
            })
    
    return JsonResponse({
        'success': False, 
        'message': 'Invalid request method'
    })


@login_required
def setup_facerecog_view(request):
    # Check if user already has face recognition setup
    try:
        profile = request.user.userprofile
        if profile.has_face_recognition():
            messages.info(request, "You already have face recognition setup.")
            return redirect('home')
    except UserProfile.DoesNotExist:
        pass
    
    return render(request, 'client/setup_facerecog.html')

from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
import json
from .decorators import profile_completion_required

# Add these imports at the top if not already present
from .models import UserProfile
from datetime import datetime

# ... [your existing imports and functions] ...

@login_required
def client_personalinfo(request):
    """
    View for users to complete their personal information
    """
    try:
        profile = request.user.userprofile
        
        # If profile is already complete, redirect to dashboard
        if profile.is_profile_complete:
            return redirect('client_dashboard')
            
    except UserProfile.DoesNotExist:
        # Create profile if it doesn't exist
        profile = UserProfile.objects.create(user=request.user)
    
    return render(request, 'client/client_personalinfo.html', {
        'profile': profile
    })


@login_required
@csrf_exempt
def save_personal_info(request):
    """
    API endpoint to save personal information from the form with file uploads
    """
    if request.method == 'POST':
        try:
            profile = request.user.userprofile
            user = request.user
            
            print("User:", request.user)
            print("Is authenticated:", request.user.is_authenticated)
            print("Method:", request.method)

            
            print(f"Received POST data: {request.POST}")
            print(f"Received FILES: {request.FILES}")
            
            # Personal Information
            if 'dob' in request.POST:
                try:
                    dob_str = request.POST.get('dob')
                    if dob_str and dob_str.strip():
                        profile.date_of_birth = datetime.strptime(dob_str, '%d/%m/%Y').date()
                except ValueError as e:
                    print(f"Date parsing error: {e}")
                    pass

            user.first_name = request.POST.get('first_name', '')
            user.last_name = request.POST.get('last_name', '')
            user.save()
            
            profile.gender = request.POST.get('gender', '')
            profile.civil_status = request.POST.get('civilStatus', '')
            profile.nationality = request.POST.get('nationality', 'Filipino')
            
            # Address Information
            profile.street_address = request.POST.get('street', '')
            profile.barangay = request.POST.get('barangay', '')
            profile.city_municipality = request.POST.get('city', '')
            profile.province = request.POST.get('province', '')
            profile.zip_code = request.POST.get('zipCode', '')
            profile.occupation = request.POST.get('occupation', '')
            
            # Health Information
            conditions = request.POST.getlist('conditions')
            profile.pre_existing_conditions = conditions
            profile.other_condition = request.POST.get('otherCondition', '')
            profile.allergies = request.POST.get('allergies', '')
            profile.current_medications = request.POST.get('medications', '')
            profile.family_medical_history = request.POST.get('familyHistory', '')
            profile.smoking_habits = request.POST.get('smoking', '')
            profile.alcohol_consumption = request.POST.get('alcohol', '')
            
            # Beneficiary Information
            profile.beneficiary_name = request.POST.get('beneficiaryName', '')
            profile.beneficiary_relationship = request.POST.get('relationship', '')
            profile.beneficiary_contact = request.POST.get('beneficiaryContact', '')
            
            # Handle file uploads
            if 'idFile' in request.FILES:
                profile.government_id_file = request.FILES['idFile']
                print(f"Saved government ID file: {request.FILES['idFile'].name}")
            
            if 'selfieFile' in request.FILES:
                profile.selfie_with_id_file = request.FILES['selfieFile']
                print(f"Saved selfie file: {request.FILES['selfieFile'].name}")
            
            profile.document_upload_date = datetime.now()
            
            # Mark as submitted for approval
            profile.submitted_for_approval = True
            profile.approval_status = 'pending'
            
            # Update completion percentage
            profile.update_completion_percentage()
            profile.save()
            
            print(f"Profile saved successfully for user: {request.user.username}")
            
            return JsonResponse({
                'success': True,
                'message': 'Profile submitted for approval successfully',
                'completion_percentage': profile.profile_completion_percentage,
                'is_complete': profile.is_profile_complete
            })
            
        except Exception as e:
            print(f"Error saving profile: {str(e)}")
            import traceback
            traceback.print_exc()
            return JsonResponse({
                'success': False,
                'message': f'Error saving profile: {str(e)}'
            })
    
    return JsonResponse({
        'success': False,
        'message': 'Invalid request method'
    })


@profile_completion_required
def protected_view(request):
    """
    Example of a view that requires profile completion
    This is just a template - you can apply the decorator to any view
    """
    return render(request, 'client/some_protected_page.html')


# Update your login redirect logic
@login_required
def client_dashboard(request):
    user = request.user
    
    try:
        profile = request.user.userprofile
    except UserProfile.DoesNotExist:
        profile = UserProfile.objects.create(user=user)
    
    # Get user's current insurance plan
    current_plan = None
    try:
        current_plan = InsurancePlanUser.objects.filter(user=user).latest('date_added')
    except InsurancePlanUser.DoesNotExist:
        pass
    
    # Get claims statistics
    claims = Claim.objects.filter(user=user)
    total_claims = claims.count()
    approved_claims = claims.filter(status='approved').count()
    pending_claims = claims.filter(status='pending').count()
    rejected_claims = claims.filter(status='rejected').count()
    
    return render(request, "client/client_dashboard.html", {
        "active_page": "client_dashboard",
        "user": user,
        "profile": profile,
        "current_plan": current_plan,
        "total_claims": total_claims,
        "approved_claims": approved_claims,
        "pending_claims": pending_claims,
        "rejected_claims": rejected_claims
    })

@login_required
@csrf_exempt
def update_profile(request):
    """
    API endpoint to update user profile information
    """
    if request.method == 'POST':
        try:
            profile = request.user.userprofile
            user = request.user
            
            # Update User model fields
            user.first_name = request.POST.get('first_name', '')
            user.last_name = request.POST.get('last_name', '')
            user.save()

            # Update Profile fields
            profile.gender = request.POST.get('gender', '')
            profile.civil_status = request.POST.get('civilStatus', '')
            profile.nationality = request.POST.get('nationality', '')
            profile.occupation = request.POST.get('occupation', '')
            
            # Address
            profile.street_address = request.POST.get('street', '')
            profile.barangay = request.POST.get('barangay', '')
            profile.city_municipality = request.POST.get('city', '')
            profile.province = request.POST.get('province', '')
            profile.zip_code = request.POST.get('zipCode', '')
            
            # Health
            profile.allergies = request.POST.get('allergies', '')
            profile.current_medications = request.POST.get('medications', '')
            profile.family_medical_history = request.POST.get('familyHistory', '')
            profile.smoking_habits = request.POST.get('smoking', '')
            profile.alcohol_consumption = request.POST.get('alcohol', '')
            
            # Beneficiary
            profile.beneficiary_name = request.POST.get('beneficiaryName', '')
            profile.beneficiary_relationship = request.POST.get('relationship', '')
            profile.beneficiary_contact = request.POST.get('beneficiaryContact', '')
            
            # Update completion percentage
            profile.update_completion_percentage()
            profile.save()
            
            return JsonResponse({
                'success': True,
                'message': 'Profile updated successfully',
                'completion_percentage': profile.profile_completion_percentage
            })
            
        except Exception as e:
            print(f"Error updating profile: {str(e)}")
            import traceback
            traceback.print_exc()
            return JsonResponse({
                'success': False,
                'message': f'Error updating profile: {str(e)}'
            })
    
    return JsonResponse({
        'success': False,
        'message': 'Invalid request method'
    })

# @login_required
# def client_insurance_plan(request):
#     user = request.user
#     profile = request.user.userprofile

#     return render(request, "client/client_insurance_plan.html", {
#         "active_page": "client_insurance_plan",
#         "user": user,
#         "profile": profile
#     })

@login_required
def client_insurance_plan(request):
    user = request.user
    profile = request.user.userprofile
    
    # Get the current insurance plan (latest one)
    current_plan = InsurancePlanUser.objects.filter(user=user).order_by('-date_added').first()

    return render(request, "client/client_insurance_plan.html", {
        "active_page": "client_insurance_plan",
        "user": user,
        "profile": profile,
        "current_plan": current_plan
    })


@login_required
def client_choose_insurance_plan(request):
    user = request.user
    profile = request.user.userprofile
    
    # Check if user is approved
    if profile.approval_status != 'approved':
        messages.warning(request, 'Your account needs to be approved before you can select an insurance plan.')
        return redirect('client_insurance_plan')
    
    # Get all available insurance plans
    plans = InsurancePlan.objects.all

    return render(request, "client/client_choose_insurance_plan.html", {
        "active_page": "client_insurance_plan",
        "user": user,
        "profile": profile,
        "plans": plans
    })

@login_required
@csrf_exempt
def save_insurance_plan(request):
    """
    API endpoint to save the selected insurance plan
    """
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            plan_id = data.get('plan_id')
            
            if not plan_id:
                return JsonResponse({
                    'success': False,
                    'message': 'No plan selected'
                })
            
            # Get the insurance plan
            try:
                insurance_plan = InsurancePlan.objects.get(id=plan_id)
            except InsurancePlan.DoesNotExist:
                return JsonResponse({
                    'success': False,
                    'message': 'Invalid insurance plan'
                })
            
            # Check if user is approved
            profile = request.user.userprofile
            if profile.approval_status != 'approved':
                return JsonResponse({
                    'success': False,
                    'message': 'Your account needs to be approved first'
                })
            
            # Create new insurance plan record for user
            InsurancePlanUser.objects.create(
                user=request.user,
                insurance_plan=insurance_plan
            )
            
            return JsonResponse({
                'success': True,
                'message': 'Insurance plan activated successfully'
            })
            
        except Exception as e:
            print(f"Error saving insurance plan: {str(e)}")
            import traceback
            traceback.print_exc()
            return JsonResponse({
                'success': False,
                'message': f'An error occurred: {str(e)}'
            })
    
    return JsonResponse({
        'success': False,
        'message': 'Invalid request method'
    })

# views.py
from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from .models import UserProfile, InsurancePlanUser

@login_required
def client_claims(request):
    user = request.user
    
    # Get user profile, handle case where profile doesn't exist
    try:
        profile = user.userprofile
    except UserProfile.DoesNotExist:
        profile = UserProfile.objects.create(user=user)
    
    # Check if user is approved - if not, show warning but don't redirect
    if profile.approval_status != 'approved':
        messages.warning(request, 'Your account needs to be approved before you can file claims.')
        # Don't redirect here - just pass the context and let template handle it
        return render(request, "client/client_claims.html", {
            "active_page": "client_claims",
            "user": user,
            "profile": profile,
            "active_plan": None,  # No active plan if not approved
            "is_approved": False,
        })
    
    # Check if user has an active insurance plan
    try:
        active_plan = InsurancePlanUser.objects.filter(user=user).order_by('-date_added').first()
    except InsurancePlanUser.DoesNotExist:
        active_plan = None
    
    if not active_plan:
        messages.info(request, 'You need to have an active insurance plan to file claims.')
        return render(request, "client/client_claims.html", {
            "active_page": "client_claims",
            "user": user,
            "profile": profile,
            "active_plan": None,
            "is_approved": True,  # Approved but no plan
        })

    return render(request, "client/client_claims.html", {
        "active_page": "client_claims",
        "user": user,
        "profile": profile,
        "active_plan": active_plan,
        "is_approved": True,
    })


@login_required
@csrf_exempt
def submit_claim(request):
    """Submit a new insurance claim"""
    if request.method == 'POST':
        try:
            # Get form data
            service_type = request.POST.get('service_type')
            date_of_service = request.POST.get('date_of_service')
            facility_name = request.POST.get('facility_name')
            doctor_name = request.POST.get('doctor_name', '')
            reason = request.POST.get('reason')
            diagnosis = request.POST.get('diagnosis')
            
            # Validate required fields
            if not all([service_type, date_of_service, facility_name, reason, diagnosis]):
                return JsonResponse({
                    'success': False,
                    'message': 'Please fill in all required fields'
                })
            
            # Get user's current insurance plan
            try:
                user_plan = InsurancePlanUser.objects.filter(user=request.user).latest('date_added')
                insurance_plan = user_plan.insurance_plan
            except InsurancePlanUser.DoesNotExist:
                return JsonResponse({
                    'success': False,
                    'message': 'You do not have an active insurance plan'
                })
            
            # Create claim
            claim = Claim.objects.create(
                user=request.user,
                insurance_plan=insurance_plan,
                service_type=service_type,
                date_of_service=date_of_service,
                facility_name=facility_name,
                doctor_name=doctor_name,
                reason=reason,
                diagnosis=diagnosis,
                status='pending'
            )
            
            # Handle file upload if present
            if 'loa_file' in request.FILES:
                claim.loa_file = request.FILES['loa_file']
                claim.save()
            
            return JsonResponse({
                'success': True,
                'message': 'Claim submitted successfully',
                'claim_id': claim.id,
                'claim_reference': f'CLM-{claim.submitted_at.year}-{claim.id}'
            })
            
        except Exception as e:
            print(f"Error submitting claim: {str(e)}")
            import traceback
            traceback.print_exc()
            return JsonResponse({
                'success': False,
                'message': f'An error occurred: {str(e)}'
            })
    
    return JsonResponse({
        'success': False,
        'message': 'Invalid request method'
    })


@login_required
def get_claim_history(request):
    """Get user's claim history"""
    try:
        claims = Claim.objects.filter(user=request.user).order_by('-submitted_at')
        
        claims_data = []
        for claim in claims:
            claims_data.append({
                'id': claim.id,
                'reference': f'CLM-{claim.submitted_at.year}-{claim.id}',
                'service_type': claim.service_type,
                'date_of_service': claim.date_of_service.strftime('%b %d, %Y'),
                'facility_name': claim.facility_name,
                'amount': str(claim.amount) if claim.amount else '-',
                'status': claim.status,
                'submitted_at': claim.submitted_at.strftime('%b %d, %Y'),
                'has_loa': bool(claim.loa_file)
            })
        
        return JsonResponse({
            'success': True,
            'claims': claims_data
        })
        
    except Exception as e:
        print(f"Error fetching claim history: {str(e)}")
        return JsonResponse({
            'success': False,
            'message': 'Failed to load claim history'
        })


@login_required
@csrf_exempt
def verify_face_for_claim(request):
    """Verify user's face for claim submission"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            
            if 'embedding' not in data:
                return JsonResponse({
                    'success': False,
                    'message': 'No face embedding provided'
                })
            
            input_embedding = np.array(data['embedding'])
            
            # Validate embedding
            if len(input_embedding) != 128:
                return JsonResponse({
                    'success': False,
                    'message': f'Invalid embedding size: {len(input_embedding)}'
                })
            
            # Get user's stored face embedding
            try:
                profile = request.user.userprofile
                if not profile.has_face_recognition():
                    return JsonResponse({
                        'success': False,
                        'message': 'Face recognition not set up for your account'
                    })
                
                stored_embedding = np.array(profile.face_embedding)
                
                # Calculate Euclidean distance
                distance = np.linalg.norm(input_embedding - stored_embedding)
                
                MATCH_THRESHOLD = 0.6
                
                print(f"Face verification for {request.user.username}: distance = {distance}")
                
                if distance < MATCH_THRESHOLD:
                    return JsonResponse({
                        'success': True,
                        'message': 'Face verification successful'
                    })
                else:
                    return JsonResponse({
                        'success': False,
                        'message': 'Face verification failed. Please try again.'
                    })
                    
            except UserProfile.DoesNotExist:
                return JsonResponse({
                    'success': False,
                    'message': 'User profile not found'
                })
                
        except json.JSONDecodeError:
            return JsonResponse({
                'success': False,
                'message': 'Invalid request data'
            })
        except Exception as e:
            print(f"Face verification error: {str(e)}")
            import traceback
            traceback.print_exc()
            return JsonResponse({
                'success': False,
                'message': f'An error occurred: {str(e)}'
            })
    
    return JsonResponse({
        'success': False,
        'message': 'Invalid request method'
    })


# Add these URLs to Client/urls.py
# In the urlpatterns list, add:

