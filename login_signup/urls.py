from django.contrib import admin
from django.urls import include, path
from django.contrib.auth import views as auth_views
from .views import signup_view, login_view, logout_view

urlpatterns = [
    path('signup/', signup_view, name='signup'),
    path('login/', login_view, name='login'),
    path('logout/', logout_view, name='logout'),
    # Password Reset
    path('password-reset/', auth_views.PasswordResetView.as_view(
        template_name='login_signup/password_reset_form.html',
        email_template_name='login_signup/password_reset_email.txt',
        subject_template_name='login_signup/password_reset_subject.txt',
        success_url='/auth/password-reset/done/',
    ), name='password_reset'),
    path('password-reset/done/', auth_views.PasswordResetDoneView.as_view(
        template_name='login_signup/password_reset_done.html',
    ), name='password_reset_done'),
    path('password-reset/confirm/<uidb64>/<token>/', auth_views.PasswordResetConfirmView.as_view(
        template_name='login_signup/password_reset_confirm.html',
        success_url='/auth/password-reset/complete/',
    ), name='password_reset_confirm'),
    path('password-reset/complete/', auth_views.PasswordResetCompleteView.as_view(
        template_name='login_signup/password_reset_complete.html',
    ), name='password_reset_complete'),
]
