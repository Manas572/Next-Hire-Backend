from django.shortcuts import render
from rest_framework.generics import CreateAPIView,ListAPIView,RetrieveAPIView
from .models import Job
from .serializers import JobSerializer,JobApplySerializer,Listing,ApplicationListSerializer
from django.shortcuts import get_object_or_404
from CreateUser.permissions import IsAuthenticatedCandidate, IsVerifiedRecruiter
from rest_framework.views import APIView
from rest_framework.response import Response
# Create your views here.
class CreateJob(CreateAPIView):
    permission_classes = [IsVerifiedRecruiter]
    serializer_class = JobSerializer
    queryset = Job.objects.all()

    def perform_create(self, serializer):
        serializer.save(recruiter=self.request.user.recruiter_profile)
        
class ApplyJob(CreateAPIView):
    permission_classes = [IsAuthenticatedCandidate]
    serializer_class = JobApplySerializer
    def get_job(self):
        if not hasattr(self, "_job"):
            self._job = get_object_or_404(Job, pk=self.kwargs["pk"])
        return self._job
    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["job"] = self.get_job()
        return context

    def perform_create(self, serializer):
        serializer.save(candidate=self.request.user.candidate_profile,job=self.get_job())

class ListAlljob(ListAPIView):
    queryset=Job.objects.filter(is_active=True).order_by("-created_at")
    serializer_class=Listing

class JobDetail(RetrieveAPIView):
    queryset=Job.objects.filter(is_active=True).select_related("recruiter")
    serializer_class=Listing

class Allappliedapplication(APIView):
    def get(self,request):
        applications=(request.user.candidate_profile.applications.select_related("job","job__recruiter"))
        serializer=ApplicationListSerializer(applications,many=True)
        return Response(serializer.data)
