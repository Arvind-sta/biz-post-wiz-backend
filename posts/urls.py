# posts/urls.py

from django.urls import path
from . import views

urlpatterns = [
    # Profile endpoints
    path('profile/create/', views.create_profile_view, name='create_profile'),
    path('profile/', views.get_profile_view, name='get_profile'),
    path('profile/update/', views.update_profile_view, name='update_profile'),

    # ✅ Logo Upload Endpoint
    path('profile/logo/upload/', views.upload_logo_view, name='upload_logo'),

    # Post endpoints
    path('generate/', views.generate_post_view, name='generate_post'),
    path('list/', views.list_posts_view, name='list_posts'),
    path('<int:post_id>/', views.get_post_view, name='get_post'),
    path('<int:post_id>/delete/', views.delete_post_view, name='delete_post'),

    # ✅ for credits
    path('admin/users/<int:user_id>/credits/', views.update_user_credits_view, name='update_user_credits'),
    path('request-credits/', views.request_credits_view, name='request_credits'),
    path('get-user-credits',views.user_credits,name='get-user-credits'),
    path('suggestions',views.get_suggestions_user,name='suggestions'),
    path("chatbot/", views.onboarding_chatbot_view, name="onboarding_chatbot"),
      # genrate  carousel images
    path('generate-carousel-post/', views.generate_carousel_post_view, name='generate_carousel_post'),


]