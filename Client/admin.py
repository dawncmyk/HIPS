from django.contrib import admin
from .models import (
    EmailVerification,
    UserProfile,
    InsurancePlan
)

@admin.register(EmailVerification)
class EmailVerificationAdmin(admin.ModelAdmin):
    list_display = ('user', 'code', 'created_at', 'is_verified')
    search_fields = ('user__username', 'code')
    list_filter = ('is_verified', 'created_at')


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'gender', 'civil_status', 'province',
                    'profile_completion_percentage', 'is_profile_complete',
                    'approval_status', 'updated_at')
    search_fields = ('user__username', 'beneficiary_name', 'city_municipality')
    list_filter = ('gender', 'civil_status', 'province', 'approval_status')
    readonly_fields = ('created_at', 'updated_at', 'profile_completion_percentage')


@admin.register(InsurancePlan)
class InsurancePlanAdmin(admin.ModelAdmin):
    list_display = ('name', 'badge', 'featured', 'price', 'period', 'maximum_coverage', 'extra_benefit_count')
    search_fields = ('name', 'badge')
    list_filter = ('featured', 'badge', 'period')