import re
from django.db import transaction
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.utils import timezone
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from .models import (User,CandidateProfile,RecruiterProfile,Education,Project,Experience,Skill)
from otplogic.models import EmailOTP


def validate_registration_password(value, email):
    user = User(email=email) if email else None
    try:
        validate_password(value, user=user)
    except DjangoValidationError as error:
        raise serializers.ValidationError(error.messages) from error
    return value


def require_verified_email(email):
    return EmailOTP.objects.filter(
        email__iexact=email,
        is_verified=True,
        expires_at__gt=timezone.now(),
    ).exists()


def consume_verified_email(email):
    verification = EmailOTP.objects.select_for_update().filter(
        email__iexact=email,
        is_verified=True,
        expires_at__gt=timezone.now(),
    ).order_by('-created_at').first()
    if verification is None:
        raise serializers.ValidationError({
            'email': 'Verify this email with the one-time code before registering.'
        })
    verification.is_verified = False
    verification.save(update_fields=['is_verified'])


def get_auth_user_data(user):
    user_data = {
        "id": user.id,
        "email": user.email,
        "role": user.role,
        "is_staff": user.is_staff,
    }
    if user.role == User.Role.RECRUITER:
        profile = getattr(user, "recruiter_profile", None)
        if profile:
            user_data.update({
                "recruiter_id": profile.id,
                "company_name": profile.company_name,
                "company_website": profile.company_website,
                "is_verified": profile.is_verified,
            })
    return user_data


class MyTokenObtainPairSerializer(TokenObtainPairSerializer):
    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token["email"] = user.email
        token["role"] = user.role
        token["is_staff"] = user.is_staff
        return token

    def validate(self, attrs):
        data = super().validate(attrs)
        data["user"] = get_auth_user_data(self.user)
        return data


class CandidateRegistrationSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(write_only=True)
    password = serializers.CharField(write_only=True)

    class Meta:
        model = CandidateProfile
        fields = ["email","password","resume_link","portfolio_url",]

    def validate_email(self, value):
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError({"error": "Email already registered."})
        if not require_verified_email(value):
            raise serializers.ValidationError('Verify this email with the one-time code before registering.')
        return value

    def validate_password(self, value):
        return validate_registration_password(value, self.initial_data.get("email"))

    @transaction.atomic
    def create(self, validated_data):
        email = validated_data.pop("email")
        password = validated_data.pop("password")
        consume_verified_email(email)
        user = User.objects.create_user(email=email,password=password,role=User.Role.CANDIDATE,)
        candidate = CandidateProfile.objects.create(user=user,**validated_data,)

        return candidate


class RecruiterRegistrationSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(write_only=True)

    password = serializers.CharField(
        write_only=True,
    )

    class Meta:
        model = RecruiterProfile
        fields = [
            "email",
            "password",
            "company_name",
            "location",
            "company_website",
        ]

    def validate_email(self, value):
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError(
                {"error": "Email already registered."}
            )
        if not require_verified_email(value):
            raise serializers.ValidationError('Verify this email with the one-time code before registering.')
        return value

    def validate_password(self, value):
        return validate_registration_password(value, self.initial_data.get("email"))

    def validate(self, attrs):
        company_name = attrs.get("company_name")
        location = attrs.get("location")

        if RecruiterProfile.objects.filter(
            company_name=company_name,
            location=location,
        ).exists():
            raise serializers.ValidationError(
                {
                    "error": (
                        "A recruiter profile for this company "
                        "at this location already exists."
                    )
                }
            )

        return attrs

    @transaction.atomic
    def create(self, validated_data):
        email = validated_data.pop("email")
        password = validated_data.pop("password")
        consume_verified_email(email)

        user = User.objects.create_user(
            email=email,
            password=password,
            role=User.Role.RECRUITER,
        )

        recruiter = RecruiterProfile.objects.create(user=user,**validated_data,)

        return recruiter
    
class EducationSerializer(serializers.ModelSerializer):
    class Meta:
        model=Education
        exclude=["candidate"]
    def validate(self, attrs):
        end_date=attrs.get("end_date")
        start_date=attrs.get("start_date")
        cgpa=attrs.get("cgpa")
        if start_date and end_date and start_date>end_date:
            raise serializers.ValidationError({"error":"end date is invalid"})
        if cgpa and cgpa<0:
            raise serializers.ValidationError({"error":"invalid cgpa"})
        
        return attrs


  
class ProjectSerializer(serializers.ModelSerializer):
    class Meta:
        model=Project
        exclude=["candidate"]

class ExperienceSerializer(serializers.ModelSerializer):
    class Meta:
        model=Experience
        exclude=["candidate"]
    def validate(self, attrs):
        end_date=attrs.get("end_date")
        start_date=attrs.get("start_date")
        currently_working=attrs.get("currently_working")
        if end_date and start_date and start_date>end_date:
            raise serializers.ValidationError({"error":"end date is invalid"})
        
        if currently_working and end_date:
            raise serializers.ValidationError({"error":"currently worling cannot have end date"})
        return attrs

class CandidateProfileSerializer(serializers.ModelSerializer):
    URL_FIELDS = (
        "profile_image",
        "resume_link",
        "portfolio_url",
        "linkedin_url",
        "github_url",
        "codolio_url",
    )
    HTTP_URL_PATTERN = re.compile(r"^https?://\S+$", re.IGNORECASE)
    PLATFORM_URL_PATTERNS = {
        "linkedin_url": re.compile(
            r"^https?://(?:www\.)?linkedin\.com/in/[^/?#\s]+/?(?:[?#]\S*)?$",
            re.IGNORECASE,
        ),
        "github_url": re.compile(
            r"^https?://(?:www\.)?github\.com/[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?/?(?:[?#]\S*)?$",
            re.IGNORECASE,
        ),
        "codolio_url": re.compile(
            r"^https?://(?:www\.)?codolio\.com/profile/[A-Za-z0-9_-]+/?(?:[?#]\S*)?$",
            re.IGNORECASE,
        ),
    }

    class Meta:
        model = CandidateProfile
        fields = ["profile_image","resume_link","portfolio_url","phone_number","linkedin_url","github_url","codolio_url","skills"]

    def validate(self, attrs):
        for field_name in self.URL_FIELDS:
            value = attrs.get(field_name)
            if value in (None, ""):
                continue
            if not self.HTTP_URL_PATTERN.fullmatch(value.strip()):
                raise serializers.ValidationError({
                    field_name: "Enter a valid URL starting with http:// or https://."
                })
            platform_pattern = self.PLATFORM_URL_PATTERNS.get(field_name)
            if platform_pattern and not platform_pattern.fullmatch(value.strip()):
                profile_type = {
                    "linkedin_url": "a LinkedIn profile URL such as https://www.linkedin.com/in/username",
                    "github_url": "a GitHub profile URL such as https://github.com/username",
                    "codolio_url": "a Codolio profile URL such as https://codolio.com/profile/username",
                }[field_name]
                raise serializers.ValidationError({
                    field_name: f"Enter {profile_type}."
                })
        return attrs


class EducationUpdSer(serializers.ModelSerializer):
    class Meta:
        model=Education
        exclude=["candidate"]

    def validate(self, attrs):
        start_date=attrs.get('start_date',self.instance.start_date)
        end_date=attrs.get('end_date',self.instance.end_date)
        cgpa=attrs.get('cgpa',self.instance.cgpa)
        if start_date and end_date and start_date>end_date:
            raise serializers.ValidationError({"error":"start data and end date is not valid"})
        if cgpa and cgpa<0:
            raise serializers.ValidationError({"error":"invalid cgpa"})

        return attrs
    
class ProjectUpdSer(serializers.ModelSerializer):
    class Meta:
        model=Project
        exclude=["candidate"]

class ExperienceUpdSer(serializers.ModelSerializer):
    class Meta:
        model=Experience
        exclude=["candidate"]

    def validate(self, attrs):
        start_date=attrs.get('start_date',self.instance.start_date)
        end_date=attrs.get('end_date',self.instance.end_date)
        currently_working=attrs.get('currently_working',self.instance.currently_working)
        if start_date and end_date and start_date>end_date:
            raise serializers.ValidationError({"error":"start data and end date is not valid"})
        if currently_working and end_date :
            raise serializers.ValidationError({"error":"currently working job cannot have end date"})

        return attrs
    
class ExperienceListSer(serializers.ModelSerializer):
    class Meta:
        model = Experience
        exclude = ["candidate"]


class EducationListSer(serializers.ModelSerializer):
    class Meta:
        model = Education
        exclude = ["candidate"]


class ProjectListSer(serializers.ModelSerializer):
    class Meta:
        model = Project
        exclude = ["candidate"]

class SkillSerializer(serializers.ModelSerializer):
    class Meta:
        model = Skill
        fields = ["id", "name"]
        
