from django.contrib import admin
from django.urls import path, include
from .. import views


app_name='sport'

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', views.home_view, name='home'),
    path('members/', views.member_list_view, name='member_list'),
    path('members/<int:member_id>/', views.member_detail_view, name='member_detail'),
    path('contribute/', views.add_contribution_view, name='add_contribution'),
    path('contribute/<int:member_id>/', views.add_contribution_view, name='add_contribution_to_member'),
]
