# Client/admin.py
from django.contrib import admin
from .models import (
    EmailVerification,
    UserProfile,
    InsurancePlan,
    InsurancePlanUser,
    Claim
)

@admin.register(EmailVerification)
class EmailVerificationAdmin(admin.ModelAdmin):
    list_display = ('user', 'code', 'created_at', 'is_verified')
    search_fields = ('user__username', 'code')
    list_filter = ('is_verified', 'created_at')
    readonly_fields = ('created_at',)


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'gender', 'civil_status', 'province',
                    'profile_completion_percentage', 'is_profile_complete',
                    'approval_status', 'updated_at', 'has_face_recognition')
    search_fields = ('user__username', 'beneficiary_name', 'city_municipality', 'user__email')
    list_filter = ('gender', 'civil_status', 'province', 'approval_status', 
                   'is_profile_complete', 'submitted_for_approval')
    readonly_fields = ('created_at', 'updated_at', 'profile_completion_percentage', 
                       'calculate_age', 'has_face_recognition')
    fieldsets = (
        ('User Information', {
            'fields': ('user', 'date_of_birth', ('gender', 'civil_status'), 'nationality')
        }),
        ('Address Information', {
            'fields': ('street_address', 'barangay', 'city_municipality', 
                      ('province', 'zip_code'))
        }),
        ('Occupation', {
            'fields': ('occupation',)
        }),
        ('Health Information', {
            'fields': ('pre_existing_conditions', 'other_condition', 'allergies',
                      'current_medications', 'family_medical_history',
                      ('smoking_habits', 'alcohol_consumption'))
        }),
        ('Beneficiary Information', {
            'fields': ('beneficiary_name', 'beneficiary_relationship', 'beneficiary_contact')
        }),
        ('Documents', {
            'fields': ('government_id_file', 'selfie_with_id_file', 'document_upload_date')
        }),
        ('Face Recognition', {
            'fields': ('face_embedding',)
        }),
        ('Profile Status', {
            'fields': ('profile_completion_percentage', 'is_profile_complete',
                      'submitted_for_approval', 'approval_status')
        }),
        ('Metadata', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def calculate_age(self, obj):
        return obj.calculate_age()
    calculate_age.short_description = 'Age'

    def has_face_recognition(self, obj):
        return obj.has_face_recognition()
    has_face_recognition.boolean = True
    has_face_recognition.short_description = 'Face Recognition'


@admin.register(InsurancePlan)
class InsurancePlanAdmin(admin.ModelAdmin):
    list_display = ('name', 'badge', 'featured', 'price', 'period', 
                    'maximum_coverage', 'extra_benefit_count')
    search_fields = ('name', 'badge', 'description')
    list_filter = ('featured', 'badge', 'period')
    list_editable = ('featured', 'badge', 'price')  # Allow quick editing
    fieldsets = (
        ('Plan Information', {
            'fields': ('name', 'description', 'badge', 'featured')
        }),
        ('Pricing', {
            'fields': (('price', 'period'), 'maximum_coverage')
        }),
        ('Benefits', {
            'fields': ('benefits', 'extra_benefit_count')
        }),
    )


@admin.register(InsurancePlanUser)
class InsurancePlanUserAdmin(admin.ModelAdmin):
    list_display = ('user', 'insurance_plan', 'date_added')
    search_fields = ('user__username', 'insurance_plan__name')
    list_filter = ('date_added', 'insurance_plan')
    readonly_fields = ('date_added',)
    autocomplete_fields = ('user', 'insurance_plan')  # For better search in admin


@admin.register(Claim)
class ClaimAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'insurance_plan', 'service_type', 
                    'date_of_service', 'status', 'amount', 'submitted_at')
    search_fields = ('user__username', 'facility_name', 'doctor_name', 
                     'service_type', 'reason', 'diagnosis')
    list_filter = ('status', 'date_of_service', 'submitted_at', 
                   'is_verified', 'insurance_plan')
    readonly_fields = ('submitted_at', 'updated_at')
    fieldsets = (
        ('User Information', {
            'fields': ('user', 'insurance_plan')
        }),
        ('Claim Details', {
            'fields': ('service_type', 'date_of_service', 'facility_name',
                      'doctor_name', 'reason', 'diagnosis')
        }),
        ('Documentation', {
            'fields': ('loa_file',)
        }),
        ('Status & Approval', {
            'fields': ('status', 'amount', 'rejection_note', 
                      'approved_by', 'is_verified')
        }),
        ('Timeline', {
            'fields': ('submitted_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    actions = ['approve_claims', 'reject_claims']

    def approve_claims(self, request, queryset):
        updated = queryset.update(status='approved', approved_by=request.user)
        self.message_user(request, f'{updated} claims approved.')
    approve_claims.short_description = "Approve selected claims"

    def reject_claims(self, request, queryset):
        updated = queryset.update(status='rejected', approved_by=request.user)
        self.message_user(request, f'{updated} claims rejected.')
    reject_claims.short_description = "Reject selected claims"