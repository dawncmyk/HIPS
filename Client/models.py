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


