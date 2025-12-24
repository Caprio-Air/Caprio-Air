from django.db import router
from django.urls import path
from rest_framework.routers import SimpleRouter

from .backViews.order_ReadyViews import readyMoldview
from .views import (
    TokenAPIView,
    DatabaseAPIView,
    HealthCheckAPIView,
    SystemInfoAPIView,
)

urlpatterns = [

    #path('token/', TokenAPIView.as_view(), name='api-token'),

    #path('', HealthCheckAPIView.as_view(), name='health-check'),
    # 数据库操作
    #path('database/<str:database_alias>/', DatabaseAPIView.as_view(), name='database-list'),
    #path('database/<str:database_alias>/<str:table_name>/', DatabaseAPIView.as_view(), name='database-query'),

    # 系统信息
    #path('system/info/', SystemInfoAPIView.as_view(), name='system-info'),
    path('apis/readyMoldview/getlist1/', readyMoldview.as_view(), name='MES看板系统'),

]