# Client\models.py
from django.db import models
from django.contrib.auth.models import User
import random
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.core.validators import MinValueValidator, MaxValueValidator
from datetime import date, datetime, timedelta

class EmailVerification(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    code = models.CharField(max_length=6)
    created_at = models.DateTimeField(auto_now_add=True)
    is_verified = models.BooleanField(default=False)

    @staticmethod
    def generate_code():
        return str(random.randint(100000, 999999))

    def __str__(self):
        return f"{self.user.username} - {self.code}"


class UserProfile(models.Model):
    # Gender Choices
    GENDER_CHOICES = [
        ('Male', 'Male'),
        ('Female', 'Female'),
        ('Other', 'Other'),
    ]
    
    # Civil Status Choices
    CIVIL_STATUS_CHOICES = [
        ('Single', 'Single'),
        ('Married', 'Married'),
        ('Divorced', 'Divorced'),
        ('Widowed', 'Widowed'),
    ]
    
    # Province Choices (add more as needed)
    PROVINCE_CHOICES = [
        ('Cebu', 'Cebu'),
        ('Metro Manila', 'Metro Manila'),
        ('Davao del Sur', 'Davao del Sur'),
        # Add other provinces here
    ]
    
    # Relationship Choices for Beneficiary
    RELATIONSHIP_CHOICES = [
        ('Spouse', 'Spouse'),
        ('Child', 'Child'),
        ('Parent', 'Parent'),
        ('Sibling', 'Sibling'),
        ('Other', 'Other'),
    ]
    
    # Smoking Habits Choices
    SMOKING_CHOICES = [
        ('never', 'Never smoked'),
        ('former', 'Former smoker'),
        ('current', 'Current smoker'),
    ]
    
    # Alcohol Consumption Choices
    ALCOHOL_CHOICES = [
        ('never', 'Never drink'),
        ('occasionally', 'Occasionally (1-2 times/month)'),
        ('moderately', 'Moderately (1-2 times/week)'),
        ('frequently', 'Frequently (3-4 times/week)'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE)
    
    # Personal Information (from HTML form)
    date_of_birth = models.DateField(null=True, blank=True)
    gender = models.CharField(max_length=10, choices=GENDER_CHOICES, blank=True)
    civil_status = models.CharField(max_length=10, choices=CIVIL_STATUS_CHOICES, blank=True)
    nationality = models.CharField(max_length=100, default='Filipino', blank=True)
    
    # Address Information
    street_address = models.CharField(max_length=255, blank=True)
    barangay = models.CharField(max_length=100, blank=True)
    city_municipality = models.CharField(max_length=100, blank=True)
    province = models.CharField(max_length=100, choices=PROVINCE_CHOICES, blank=True)
    zip_code = models.CharField(max_length=10, blank=True)
    
    # Occupation
    occupation = models.CharField(max_length=100, blank=True)
    
    # Health Information
    pre_existing_conditions = models.JSONField(default=list, blank=True)  # Store list of conditions
    other_condition = models.CharField(max_length=255, blank=True)  # For "Other" condition
    allergies = models.TextField(blank=True)
    current_medications = models.TextField(blank=True)
    family_medical_history = models.TextField(blank=True)
    smoking_habits = models.CharField(max_length=10, choices=SMOKING_CHOICES, blank=True)
    alcohol_consumption = models.CharField(max_length=20, choices=ALCOHOL_CHOICES, blank=True)
    
    # Beneficiary Information
    beneficiary_name = models.CharField(max_length=255, blank=True)
    beneficiary_relationship = models.CharField(max_length=20, choices=RELATIONSHIP_CHOICES, blank=True)
    beneficiary_contact = models.CharField(max_length=20, blank=True)
    
    # Document Information
    government_id_file = models.FileField(upload_to='documents/government_ids/', null=True, blank=True)
    selfie_with_id_file = models.FileField(upload_to='documents/selfies_with_id/', null=True, blank=True)
    document_upload_date = models.DateTimeField(null=True, blank=True)
    
    # Profile Completion Tracking
    profile_completion_percentage = models.IntegerField(
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(100)]
    )
    
    # Profile Status
    is_profile_complete = models.BooleanField(default=False)
    submitted_for_approval = models.BooleanField(default=False)
    approval_status = models.CharField(
        max_length=20,
        choices=[
            ('pending', 'Pending'),
            ('approved', 'Approved'),
            ('rejected', 'Rejected'),
        ],
        default='pending'
    )
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Face recognition
    face_embedding = models.JSONField(null=True, blank=True)

    def __str__(self):
        return self.user.username
    
    def has_face_recognition(self):
        """Check if user has face recognition set up"""
        return self.face_embedding is not None and len(self.face_embedding) == 128
    
    def calculate_age(self):
        """Calculate age from date of birth"""
        if self.date_of_birth:
            today = date.today()
            return today.year - self.date_of_birth.year - ((today.month, today.day) < (self.date_of_birth.month, self.date_of_birth.day))
        return None
    
    def update_completion_percentage(self):
        """Calculate and update profile completion percentage"""
        total_fields = 0
        filled_fields = 0
        
        # Personal Information (7 fields)
        personal_fields = [
            self.date_of_birth,
            self.gender,
            self.civil_status,
            self.nationality,
            self.occupation,
        ]
        
        # Address fields (5 fields)
        address_fields = [
            self.street_address,
            self.barangay,
            self.city_municipality,
            self.province,
            self.zip_code,
        ]
        
        # Health Information (6 fields)
        health_fields = [
            self.allergies,
            self.current_medications,
            self.family_medical_history,
            self.smoking_habits,
            self.alcohol_consumption,
        ]
        # Check if pre-existing conditions exist
        health_fields.append(len(self.pre_existing_conditions) > 0 or bool(self.other_condition))
        
        # Beneficiary Information (3 fields)
        beneficiary_fields = [
            self.beneficiary_name,
            self.beneficiary_relationship,
            self.beneficiary_contact,
        ]
        
        # Documents (2 fields)
        document_fields = [
            self.government_id_file,
            self.selfie_with_id_file,
        ]
        
        # Count all fields
        all_fields = personal_fields + address_fields + health_fields + beneficiary_fields + document_fields
        total_fields = len(all_fields)
        
        # Count filled fields
        for field in all_fields:
            if isinstance(field, bool):
                if field:
                    filled_fields += 1
            elif field:  # For non-boolean fields
                filled_fields += 1
        
        # Calculate percentage
        if total_fields > 0:
            self.profile_completion_percentage = int((filled_fields / total_fields) * 100)
        
        # Update is_profile_complete
        self.is_profile_complete = self.profile_completion_percentage >= 80
        
        self.save()
    
    class Meta:
        ordering = ['-updated_at']


@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        UserProfile.objects.get_or_create(user=instance)


@receiver(post_save, sender=User)
def save_user_profile(sender, instance, **kwargs):
    try:
        instance.userprofile.save()
    except UserProfile.DoesNotExist:
        UserProfile.objects.create(user=instance)


# Add to your existing models.py

class InsurancePlan(models.Model):
    """Model to store insurance plan details"""
    
    # Plan Types
    PLAN_TYPES = [
        ('basic', 'Basic Health Care'),
        ('premium', 'Premium Health Plus'),
        ('family', 'Family Care Package'),
        ('custom', 'Custom Plan'),
    ]
    
    # Status Choices
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('inactive', 'Inactive'),
        ('archived', 'Archived'),
    ]
    
    # Plan details
    plan_type = models.CharField(max_length=20, choices=PLAN_TYPES, default='basic')
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    
    # Pricing and coverage
    monthly_price = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    annual_price = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    maximum_coverage = models.DecimalField(max_digits=15, decimal_places=2, default=0.00)
    coverage_period = models.CharField(max_length=50, default="Monthly")  # Monthly/Annual
    
    # Benefits and features (stored as JSON for flexibility)
    benefits = models.JSONField(default=list)  # List of benefit strings
    features = models.JSONField(default=dict)  # More structured features
    
    # Plan status and metadata
    is_featured = models.BooleanField(default=False)
    is_popular = models.BooleanField(default=False)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')
    display_order = models.IntegerField(default=0)  # For ordering in UI
    
    # Admin tracking
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, 
                                   related_name='created_plans')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    effective_from = models.DateField(null=True, blank=True)
    effective_to = models.DateField(null=True, blank=True)
    
    # For family plans
    covers_spouse = models.BooleanField(default=False)
    covers_children = models.BooleanField(default=False)
    max_children_covered = models.IntegerField(default=0)
    max_age_children = models.IntegerField(default=18, help_text="Maximum age for children coverage")
    
    # Medical coverage specifics
    covers_hospitalization = models.BooleanField(default=False)
    covers_outpatient = models.BooleanField(default=False)
    covers_emergency = models.BooleanField(default=False)
    covers_maternity = models.BooleanField(default=False)
    covers_dental = models.BooleanField(default=False)
    covers_vision = models.BooleanField(default=False)
    covers_prescription = models.BooleanField(default=False)
    
    # Limits and deductibles
    annual_deductible = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    co_payment_percentage = models.DecimalField(max_digits=5, decimal_places=2, default=0.00)
    max_claim_per_year = models.DecimalField(max_digits=15, decimal_places=2, default=0.00)
    
    # Network and restrictions
    hospital_network = models.JSONField(default=list)  # List of hospital IDs or names
    allowed_procedures = models.JSONField(default=list)  # List of covered procedures
    excluded_conditions = models.JSONField(default=list)  # List of excluded conditions
    
    class Meta:
        ordering = ['display_order', 'name']
        verbose_name = 'Insurance Plan'
        verbose_name_plural = 'Insurance Plans'
    
    def __str__(self):
        return f"{self.name} - ₱{self.monthly_price}/month"
    
    def save(self, *args, **kwargs):
        # Auto-calculate annual price if not set
        if not self.annual_price and self.monthly_price:
            self.annual_price = self.monthly_price * 12
        
        # Set plan type based on name if not specified
        if not self.plan_type:
            if 'basic' in self.name.lower():
                self.plan_type = 'basic'
            elif 'premium' in self.name.lower():
                self.plan_type = 'premium'
            elif 'family' in self.name.lower():
                self.plan_type = 'family'
        
        super().save(*args, **kwargs)
    
    def get_current_subscribers_count(self):
        """Get count of active subscribers for this plan"""
        return self.insuranceplanuser_set.filter(
            is_active=True,
            end_date__isnull=True
        ).count()
    
    def is_available_for_user(self, user):
        """Check if plan is available for a specific user"""
        # Check age restrictions for family plans
        if self.plan_type == 'family':
            user_profile = user.userprofile
            age = user_profile.calculate_age() if user_profile.date_of_birth else None
            # Family plans typically have no age restrictions for primary
            return True
        return True
    
    def get_coverage_details(self):
        """Return structured coverage details"""
        return {
            'maximum_coverage': float(self.maximum_coverage),
            'monthly_price': float(self.monthly_price),
            'annual_price': float(self.annual_price),
            'covers_hospitalization': self.covers_hospitalization,
            'covers_outpatient': self.covers_outpatient,
            'covers_emergency': self.covers_emergency,
            'covers_maternity': self.covers_maternity,
            'co_payment': float(self.co_payment_percentage),
            'deductible': float(self.annual_deductible),
        }


class InsurancePlanUser(models.Model):
    """Associative table linking users to insurance plans"""
    
    # Status choices
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('pending', 'Pending Payment'),
        ('suspended', 'Suspended'),
        ('cancelled', 'Cancelled'),
        ('expired', 'Expired'),
    ]
    
    # Payment status
    PAYMENT_STATUS_CHOICES = [
        ('paid', 'Paid'),
        ('pending', 'Pending'),
        ('failed', 'Failed'),
        ('refunded', 'Refunded'),
        ('partial', 'Partial'),
    ]
    
    # Foreign keys
    insurance_plan = models.ForeignKey(InsurancePlan, on_delete=models.PROTECT)
    user_profile = models.ForeignKey(UserProfile, on_delete=models.CASCADE)
    
    # Subscription details
    subscription_id = models.CharField(max_length=50, unique=True, blank=True)
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    renewal_date = models.DateField(null=True, blank=True)
    
    # Status
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    is_active = models.BooleanField(default=False)
    is_current = models.BooleanField(default=False)  # Mark as current plan
    
    # Payment details (simplified for simulation)
    payment_status = models.CharField(max_length=20, choices=PAYMENT_STATUS_CHOICES, default='pending')
    payment_method = models.CharField(max_length=50, blank=True)  # gcash, maya, card, bank, etc.
    last_payment_date = models.DateField(null=True, blank=True)
    next_payment_date = models.DateField(null=True, blank=True)
    
    # For family plans
    covers_spouse = models.BooleanField(default=False)
    spouse_name = models.CharField(max_length=255, blank=True)
    spouse_dob = models.DateField(null=True, blank=True)
    
    covers_children = models.BooleanField(default=False)
    children_details = models.JSONField(default=list)  # List of children details
    
    # Coverage specifics for this subscription
    coverage_amount = models.DecimalField(max_digits=15, decimal_places=2, null=True, blank=True)
    used_coverage = models.DecimalField(max_digits=15, decimal_places=2, default=0.00)
    remaining_coverage = models.DecimalField(max_digits=15, decimal_places=2, default=0.00)
    
    # Claim statistics
    total_claims = models.IntegerField(default=0)
    successful_claims = models.IntegerField(default=0)
    total_claim_amount = models.DecimalField(max_digits=15, decimal_places=2, default=0.00)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    notes = models.TextField(blank=True)
    
    class Meta:
        ordering = ['-start_date']
        verbose_name = 'User Insurance Plan'
        verbose_name_plural = 'User Insurance Plans'
        unique_together = ['user_profile', 'insurance_plan', 'start_date']
    
    def __str__(self):
        return f"{self.user_profile.user.username} - {self.insurance_plan.name} ({self.status})"
    
    def save(self, *args, **kwargs):
        # Generate subscription ID if not provided
        if not self.subscription_id:
            timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
            user_id = str(self.user_profile.user.id).zfill(6)
            plan_id = str(self.insurance_plan.id).zfill(3)
            self.subscription_id = f"SUB-{timestamp}-{user_id}-{plan_id}"
        
        # Set end date if not provided (default 1 year from start)
        if self.start_date and not self.end_date:
            self.end_date = self.start_date + timedelta(days=365)
        
        # Calculate renewal date (1 month from start for monthly plans)
        if self.start_date and not self.renewal_date:
            self.renewal_date = self.start_date + timedelta(days=30)
        
        # Calculate remaining coverage
        if self.coverage_amount is None:
            self.coverage_amount = self.insurance_plan.maximum_coverage
        
        self.remaining_coverage = self.coverage_amount - self.used_coverage
        
        # Update is_current flag - only one plan can be current per user
        if self.is_current:
            # Set all other plans for this user as not current
            InsurancePlanUser.objects.filter(
                user_profile=self.user_profile
            ).exclude(id=self.id).update(is_current=False)
        
        super().save(*args, **kwargs)
    
    def get_current_plan_for_user(user_profile):
        """Get the current active plan for a user"""
        return InsurancePlanUser.objects.filter(
            user_profile=user_profile,
            is_current=True,
            is_active=True,
            status='active'
        ).first()
    
    def get_all_user_plans(user_profile):
        """Get all plans for a user, ordered by date"""
        return InsurancePlanUser.objects.filter(
            user_profile=user_profile
        ).order_by('-start_date')
    
    def activate_subscription(self):
        """Activate the subscription"""
        self.status = 'active'
        self.is_active = True
        self.payment_status = 'paid'
        self.save()
        
        # Mark as current plan
        self.is_current = True
        self.save()
    
    def cancel_subscription(self, reason=""):
        """Cancel the subscription"""
        self.status = 'cancelled'
        self.is_active = False
        self.is_current = False
        if reason:
            self.notes += f"\nCancelled on {datetime.now().date()}: {reason}"
        self.save()
    
    def renew_subscription(self):
        """Renew the subscription for another term"""
        if self.status == 'active' and self.end_date:
            # Extend by 1 year
            new_start_date = self.end_date
            new_end_date = new_start_date + timedelta(days=365)
            
            # Create a new subscription record
            new_subscription = InsurancePlanUser(
                insurance_plan=self.insurance_plan,
                user_profile=self.user_profile,
                start_date=new_start_date,
                end_date=new_end_date,
                status='active',
                is_active=True,
                is_current=True,
                payment_status='paid',
                payment_method=self.payment_method,
                coverage_amount=self.coverage_amount,
                covers_spouse=self.covers_spouse,
                spouse_name=self.spouse_name,
                covers_children=self.covers_children,
                children_details=self.children_details
            )
            new_subscription.save()
            
            # Deactivate old subscription
            self.is_current = False
            self.save()
            
            return new_subscription
        return None
    
    def get_plan_details(self):
        """Get detailed plan information for this subscription"""
        plan = self.insurance_plan
        return {
            'subscription_id': self.subscription_id,
            'plan_name': plan.name,
            'plan_description': plan.description,
            'monthly_price': float(plan.monthly_price),
            'coverage_amount': float(self.coverage_amount),
            'used_coverage': float(self.used_coverage),
            'remaining_coverage': float(self.remaining_coverage),
            'start_date': self.start_date,
            'end_date': self.end_date,
            'status': self.status,
            'payment_status': self.payment_status,
            'benefits': plan.benefits,
            'covers_spouse': self.covers_spouse,
            'covers_children': self.covers_children,
        }


# Add a method to UserProfile to get current plan
def get_current_insurance_plan(self):
    """Get the current insurance plan for this user"""
    current_subscription = InsurancePlanUser.objects.filter(
        user_profile=self,
        is_current=True,
        is_active=True,
        status='active'
    ).first()
    
    if current_subscription:
        return current_subscription.insurance_plan
    return None

def get_insurance_history(self):
    """Get all insurance plans for this user"""
    return InsurancePlanUser.objects.filter(
        user_profile=self
    ).order_by('-start_date')

# Add these methods to UserProfile class
UserProfile.get_current_insurance_plan = get_current_insurance_plan
UserProfile.get_insurance_history = get_insurance_history