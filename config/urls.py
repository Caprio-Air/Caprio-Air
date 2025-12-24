"""
URL configuration for globals project.

The `urlpatterns` list routes URLs to backViews. For more information please see:
    https://docs.djangoproject.com/en/4.2/topics/http/urls/
Examples:
Function backViews
    1. Add an import:  from my_app import backViews
    2. Add a URL to urlpatterns:  path('', backViews.home, name='home')
Class-based backViews
    1. Add an import:  from other_app.backViews import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.urls import path, include, re_path
from django.views.generic import RedirectView
from drf_yasg import openapi
from drf_yasg.views import get_schema_view
from rest_framework import permissions

from api.views import HealthCheckAPIView
from config.swagger import CustomOpenAPISchemaGenerator

schema_view = get_schema_view(
    openapi.Info(
        title="mos Backend API",
        default_version='v1',
        description="Pure globals API service with security and multi-database support",
        terms_of_service="https://www.google.com/policies/terms/",
        contact=openapi.Contact(email="contact@example.com"),
        license=openapi.License(name="BSD License"),
    ),
    public=True,
    permission_classes=[permissions.AllowAny],
    generator_class=CustomOpenAPISchemaGenerator,
)

urlpatterns = [
    path('', RedirectView.as_view(url='/docs/', permanent=False), name='home'),
    path('docs/', schema_view.with_ui('swagger', cache_timeout=0), name='schema-swagger-ui'),

    # API路由
    path('api/', include('api.urls')),
    #re_path(
    #    r"^api-auth/", include("rest_framework.urls", namespace="rest_framework")
    #),
]
