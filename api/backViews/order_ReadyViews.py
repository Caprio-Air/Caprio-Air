from drf_yasg.utils import swagger_auto_schema
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from api.authentication import APIKeyAuthentication
from api.callProcedure import call_stored_procedure_value


class readyMoldview(APIView):
    authentication_classes = [APIKeyAuthentication]
    permission_classes = [IsAuthenticated]

    @swagger_auto_schema(
        operation_summary="MES看板数据获取", operation_description="获取MES系统中看板所需的就绪模具列表数据。", tags=["MES系统"]
    )

    def get(self, request):
        paramsDict = [1]
        deptss = call_stored_procedure_value('getmacs', paramsDict)
        return Response({'message': deptss})

