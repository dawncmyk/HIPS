# Client\views.py
from django.shortcuts import render, redirect, get_object_or_404
from django.core.mail import send_mail
from django.contrib import messages
from django.contrib.auth.models import User
from django.contrib.auth import login, authenticate
from django.conf import settings

from .models import EmailVerification, UserProfile
from .forms import ClientRegisterForm

from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
import json
import numpy as np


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
                    return JsonResponse({
                        'success': True,
                        'message': 'Login successful',
                        'redirect': '/'  # Change to your dashboard URL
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
                    return JsonResponse({
                        'success': True,
                        'message': f'Welcome back, {best_match.email}!',
                        'redirect': '/'  # Change to your dashboard URL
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