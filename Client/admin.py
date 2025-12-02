from django.contrib import admin
from .models import (
    EmailVerification,
    UserProfile,
    InsurancePlan,
    InsurancePlanUser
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
    list_display = (
        'name', 'plan_type', 'monthly_price', 'annual_price',
        'maximum_coverage', 'status', 'display_order', 'is_featured', 'is_popular'
    )
    search_fields = ('name', 'plan_type')
    list_filter = ('plan_type', 'status', 'is_featured', 'is_popular')
    ordering = ('display_order', 'name')


@admin.register(InsurancePlanUser)
class InsurancePlanUserAdmin(admin.ModelAdmin):
    list_display = (
        'subscription_id', 'user_profile', 'insurance_plan',
        'start_date', 'end_date', 'status', 'payment_status',
        'is_active', 'is_current'
    )
    search_fields = ('subscription_id', 'user_profile__user__username', 'insurance_plan__name')
    list_filter = ('status', 'payment_status', 'is_active', 'is_current')
    readonly_fields = ('subscription_id', 'created_at', 'updated_at')
