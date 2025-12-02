from django.shortcuts import redirect
from django.contrib.auth.decorators import login_required
from functools import wraps

def profile_completion_required(view_func):
    """
    Decorator to check if user has completed their profile.
    If not, redirect to personal info page.
    """
    @wraps(view_func)
    @login_required
    def _wrapped_view(request, *args, **kwargs):
        try:
            profile = request.user.userprofile
            
            # Check if profile is complete (you can adjust this condition)
            # For initial check, we can check if essential fields are filled
            has_essential_info = (
                profile.date_of_birth and 
                profile.gender and 
                profile.civil_status and 
                profile.street_address and 
                profile.barangay and 
                profile.city_municipality and 
                profile.province
            )
            
            if not has_essential_info:
                return redirect('client_personalinfo')
                
        except AttributeError:
            # UserProfile doesn't exist
            return redirect('client_personalinfo')
        
        return view_func(request, *args, **kwargs)
    
    return _wrapped_view