from django.contrib import admin
from django.urls import path
from CreateUser.views import hello,reg_candidate,reg_recruiter,education_register,project_register,experience_register,CandidateProfileView,EducationListView,ExperienceListView,ProjectListView,ProjectUpd,ExperienceUpd,EducationUpd,skilllist
from jobposting.views import CreateJob,ListAlljob,ApplyJob,JobDetail,Allappliedapplication
from resume.views import ResumeListCreateView,ResumeOwnerDetailView,PublicResumeListView,PublicResumeView
from CreateUser.cookie_views import (CookieTokenObtainPairView,CookieTokenRefreshView,CsrfTokenView,LogoutView,)
from ninja import NinjaAPI
from interview.api import interview_router
from interview.views import  get_question
from cf.api import api as cf_api
from CreateUser.permissions import candidate_cookie_auth
from recruiter.views import job_count,app_count,recruiter_applications,application_details
from reportgeneration.views import ReportGeneration
from otplogic.otpapi import router as otp_router
from cf.views import CFProfiles
api = NinjaAPI(auth=candidate_cookie_auth, urls_namespace="interview_api")
api.add_router("", interview_router)
api.add_router("/auth/", otp_router)

urlpatterns = [
    path('admin/', admin.site.urls),
    path("api/", api.urls),
    path("api/cf/", cf_api.urls),
    path("api/csrf/", CsrfTokenView.as_view(), name="csrf_token"),
    path('api/token/', CookieTokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/token/refresh/', CookieTokenRefreshView.as_view(), name='token_refresh'),
    path('api/logout/', LogoutView.as_view(), name='logout'),
    path("createcandidate/", reg_candidate.as_view(), name="Register_Candidate"),
    path("createcandiadte/", reg_candidate.as_view(), name="Register_Candidate_legacy"),
    path("me/",CandidateProfileView.as_view(),name="Candidate_profile"),
    path("edu/",EducationListView.as_view(),name="education_info"),
    path("exp/",ExperienceListView.as_view(),name="experience_info"),
    path("pro/",ProjectListView.as_view(),name="project_info"),
    path("eduupd/<int:pk>/",EducationUpd.as_view(),name="education_update"),
    path("expupd/<int:pk>/",ExperienceUpd.as_view(),name="experience_update"),
    path("proupd/<int:pk>/",ProjectUpd.as_view(),name="project_update"),
    path("createrecruiter/",reg_recruiter.as_view(),name="Register_recruiter"),
    path("education/",education_register.as_view(),name="education_register"),
    path("experience/",experience_register.as_view(),name="experience_register"),
    path("project/",project_register.as_view(),name="project_register"),
    path("createjob/",CreateJob.as_view(),name="Create_job"),
    path("listjob/",ListAlljob.as_view(),name="List_job"),
    path("listjob/<int:pk>/", JobDetail.as_view(), name="job-detail"),
    path("apply/<int:pk>/", ApplyJob.as_view(), name="apply-detail"),
    path("skills/",skilllist.as_view(),name="skill_set"),
    path("interviewquestion/",get_question,name="interview_question"),
    path('jobcount/<int:recruiter_id>/',job_count,name='job_count'),
    path('applicationcount/<int:recruiter_id>/',app_count,name='application_count'),
    path('applicationinfo/<int:recruiter_id>/',recruiter_applications,name='application_info'),
    path('applicationdetails/<int:recruiter_id>/',application_details,name='application_details'),
    path('health/',hello,name='health'),
    path("createresume/", ResumeListCreateView.as_view(), name="Create_resume"),
    path("resume/<int:pk>/", ResumeOwnerDetailView.as_view(), name="resume-detail"),
    path("public/resumes/", PublicResumeListView.as_view(), name="public-resume-list"),
    path("public/resume/<slug:slug>/", PublicResumeView.as_view(), name="public-resume"),
    path("report/<int:pk>/", ReportGeneration.as_view(), name="report-generation"),
    path("Cfaccounts/",CFProfiles.as_view(),name="cf_accounts"),
    path("allapplications/",Allappliedapplication.as_view(),name="all_applications"),
]
