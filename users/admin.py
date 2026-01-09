from django import forms
from django.contrib import admin
from django.contrib.auth.models import Group
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.forms import ReadOnlyPasswordHashField
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _
from django.contrib import messages

from .models import *


class UserCreationForm(forms.ModelForm):
    """A form for creating new users. Includes all the required
    fields, plus a repeated password."""
    password1 = forms.CharField(label='Password', widget=forms.PasswordInput)
    password2 = forms.CharField(label='Password confirmation', widget=forms.PasswordInput)

    class Meta:
        model = MyUser
        fields = '__all__'

    def clean_password2(self):
        # Check that the two password entries match
        password1 = self.cleaned_data.get("password1")
        password2 = self.cleaned_data.get("password2")
        if password1 and password2 and password1 != password2:
            raise ValidationError("Passwords don't match")
        return password2

    def save(self, commit=True):
        # Save the provided password in hashed format
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password1"])
        if commit:
            user.save()
        return user


class AdminCreationForm(forms.ModelForm):
    """A form for creating new users. Includes all the required
    fields, plus a repeated password."""
    password1 = forms.CharField(label='Password', widget=forms.PasswordInput)
    password2 = forms.CharField(label='Password confirmation', widget=forms.PasswordInput)

    class Meta:
        model = MyUser
        fields = '__all__'

    def clean_password2(self):
        # Check that the two password entries match
        password1 = self.cleaned_data.get("password1")
        password2 = self.cleaned_data.get("password2")
        if password1 and password2 and password1 != password2:
            raise ValidationError("Passwords don't match")
        return password2

    def save(self, commit=True):
        # Save the provided password in hashed format
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password1"])
        if commit:
            user.save()
        return user


class UserChangeForm(forms.ModelForm):
    """A form for updating users. Includes all the fields on
    the user, but replaces the password field with admin's
    disabled password hash display field.
    """
    password = ReadOnlyPasswordHashField()

    class Meta:
        model = MyUser
        fields = '__all__'


class AdminChangeForm(forms.ModelForm):
    """A form for updating users. Includes all the fields on
    the user, but replaces the password field with admin's
    disabled password hash display field.
    """
    password = ReadOnlyPasswordHashField()

    class Meta:
        model = MyUser
        fields = '__all__'


class UserAdmin(BaseUserAdmin):
    list_display = ('id_number', 'role', 'is_staff', 'is_active')
    list_filter = ('role', 'is_staff', 'is_active')
    search_fields = ('email', 'first_name', 'last_name')
    ordering = ('email',)
    fieldsets = (
        (None, {'fields': ('email', 'password','company')}),
        ('Permissions', {'fields': ('role', 'is_staff', 'is_active', 'groups', 'user_permissions')}),
    )
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('email', 'first_name', 'last_name', 'role', 'password1', 'password2'),
        }),
    )


class PersonalProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'first_name', 'last_name', 'email', 'phone', 'gender', 'location')
    search_fields = ('user__id_number', 'first_name', 'last_name', 'email', 'phone', 'location')
    list_filter = ('gender', 'location')
    readonly_fields = ('created_at', 'updated_at')
    fieldsets = (
        ('User Information', {
            'fields': ('user', 'first_name', 'last_name', 'email', 'phone')
        }),
        ('Location Information', {
            'fields': ('address', 'city', 'state', 'zip_code', 'location')
        }),
        ('Personal Information', {
            'fields': ('gender', 'date_of_birth')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "user":
            # Only show users that don't have a profile yet
            kwargs["queryset"] = MyUser.objects.filter(profile__isnull=True)
        return super().formfield_for_foreignkey(db_field, request, **kwargs)

    def save_model(self, request, obj, form, change):
        try:
            super().save_model(request, obj, form, change)
        except Exception as e:
            self.message_user(request, f"Error saving profile: {str(e)}", level=messages.ERROR)


class GoogleFormResponseAdmin(admin.ModelAdmin):
    list_display = ('response_id', 'get_id_number', 'submission_time', 'respondent_email')
    search_fields = ('response_id', 'respondent_email')
    readonly_fields = ('form_id', 'response_id', 'respondent_email', 'submission_time', 'answers', 'created_at', 'updated_at')
    ordering = ('-submission_time',)

    def get_id_number(self, obj):
        # Extract ID number from answers
        if 'ID Number' in obj.answers:
            return obj.answers['ID Number']
        return '-'
    get_id_number.short_description = 'ID Number'
    get_id_number.admin_order_field = 'answers'

    def get_search_results(self, request, queryset, search_term):
        # Get the base queryset
        queryset, use_distinct = super().get_search_results(request, queryset, search_term)
        
        # If there's a search term, also search in the answers JSON field for ID Number
        if search_term:
            # Create a new queryset that includes matches in the answers JSON field
            from django.db.models import Q
            queryset |= self.model.objects.filter(answers__contains={'ID Number': search_term})
            use_distinct = True
            
        return queryset, use_distinct


class FormSubmissionAdmin(admin.ModelAdmin):
    list_display = ('id', 'topic', 'submitted_by', 'submitted_by_type', 'status', 'created_at')
    list_filter = ('status', 'submitted_by_type', 'created_at')
    search_fields = ('submitted_by__id_number', 'data__ID Number', 'topic__title')
    readonly_fields = ('created_at', 'updated_at')
    ordering = ('-created_at',)

    def get_search_results(self, request, queryset, search_term):
        # Get the base queryset
        queryset, use_distinct = super().get_search_results(request, queryset, search_term)
        
        # If there's a search term, also search in the data JSON field for ID Number
        if search_term:
            # Create a new queryset that includes matches in the data JSON field
            from django.db.models import Q
            queryset |= self.model.objects.filter(submitted_by__id_number=search_term)
            use_distinct = True
            
        return queryset, use_distinct


# Now register the new UserAdmin...
admin.site.register(MyUser, UserAdmin)
admin.site.register(PersonalProfile, PersonalProfileAdmin)
admin.site.register(PublicParticipationTopic)
admin.site.register(UploadedPicture)
admin.site.register(FormSubmission, FormSubmissionAdmin)
admin.site.register(FormField)
admin.site.register(Partner)
admin.site.register(TopicFormField)
admin.site.register(GoogleFormResponse, GoogleFormResponseAdmin)
# admin.site.unregister(Group)
