import re
from rest_framework import serializers
from .models import Job,Application

EMAIL_RE = re.compile(
    r"^(?!\.)(?!.*\.\.)[A-Za-z0-9._%+-]+(?<!\.)@(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?\.)+[A-Za-z]{2,24}$"
)
GITHUB_URL_RE = re.compile(
    r"^https://(?:www\.)?github\.com/(?!-)(?!.*--)[A-Za-z0-9-]{1,39}(?<!-)/?$",
    re.IGNORECASE,
)
LINKEDIN_URL_RE = re.compile(
    r"^https://(?:www\.)?linkedin\.com/in/[A-Za-z0-9_-]{3,100}/?$",
    re.IGNORECASE,
)
CODOLIO_URL_RE = re.compile(
    r"^https://(?:www\.)?codolio\.com/profile/[A-Za-z0-9._-]{2,50}/?$",
    re.IGNORECASE,
)


class JobSerializer(serializers.ModelSerializer):
    class Meta:
        model = Job
        fields = ["title", "description", "location", "salary"]

    def validate(self, attrs):
        salary = attrs.get("salary")
        recruiter=self.context["request"].user.recruiter_profile
        title=attrs.get("title")
        if salary is not None and salary <= 0:
            raise serializers.ValidationError({"error": "Salary cannot be less than or equal to 0"})
        
        if Job.objects.filter(recruiter=recruiter,title__iexact=title,is_active=True).exists():
            raise serializers.ValidationError({"error":"Job with Same recruiter already exist with Active Status"})
        
        return attrs
    
class JobApplySerializer(serializers.ModelSerializer):
    class Meta:
        model=Application
        fields=["email","resume_link","portfolio_url","linkedin_url","codolio_url","github_url"]

    def validate_email(self, value):
        cleaned = (value or "").strip()
        if not EMAIL_RE.fullmatch(cleaned):
            raise serializers.ValidationError("Enter a valid email address (e.g. you@example.com).")
        return cleaned

    def validate_github_url(self, value):
        cleaned = (value or "").strip()
        if not cleaned:
            return ""
        if not GITHUB_URL_RE.fullmatch(cleaned):
            raise serializers.ValidationError("Enter a valid GitHub profile URL (e.g. https://github.com/username).")
        return cleaned

    def validate_linkedin_url(self, value):
        cleaned = (value or "").strip()
        if not cleaned:
            return ""
        if not LINKEDIN_URL_RE.fullmatch(cleaned):
            raise serializers.ValidationError("Enter a valid LinkedIn profile URL (e.g. https://linkedin.com/in/username).")
        return cleaned

    def validate_codolio_url(self, value):
        cleaned = (value or "").strip()
        if not cleaned:
            return ""
        if not CODOLIO_URL_RE.fullmatch(cleaned):
            raise serializers.ValidationError("Enter a valid Codolio profile URL (e.g. https://codolio.com/profile/username).")
        return cleaned

    def validate(self,attrs):
        candidate=self.context["request"].user.candidate_profile
        job = self.context["job"]
        resume_link=attrs.get("resume_link")
        
        if job.is_active==False :
            raise serializers.ValidationError({"error":"This job is not active"})
        
        if Application.objects.filter(candidate=candidate,job=job).exists():
            raise serializers.ValidationError({"error":"You have applied already"})
        
        return attrs
    
class Listing(serializers.ModelSerializer):
    company_name = serializers.CharField(
        source="recruiter.company_name",
        read_only=True
    )
    company_website = serializers.URLField(
        source="recruiter.company_website",
        read_only=True
    )

    class Meta:
        model = Job
        fields = ["id","title","location","salary","description","created_at","company_name","company_website",]


class ApplicationListSerializer(serializers.ModelSerializer):
    job = Listing(read_only=True)

    class Meta:
        model = Application
        fields = ["id","job","email","resume_link","portfolio_url","linkedin_url","github_url","codolio_url","statustype","applied_at",]
        


