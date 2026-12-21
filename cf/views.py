from rest_framework.views import APIView
from rest_framework.response import Response
from .models import CfAccount

class CFProfiles(APIView):
    def get(self, request):
        handles = CfAccount.objects.filter(user=request.user).values_list("handle", flat=True)
        return Response(list(handles))