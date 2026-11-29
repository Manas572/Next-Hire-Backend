import hashlib
import hmac
import logging
import secrets
from datetime import timedelta

import requests
from django.conf import settings
from django.db import transaction
from django.utils import timezone

from .models import EmailOTP

logger = logging.getLogger(__name__)

OTP_LENGTH = 6
OTP_TTL = timedelta(minutes=10)
RESEND_COOLDOWN = timedelta(seconds=60)
MAX_ATTEMPTS = 5


class OTPError(Exception):
    def __init__(self, message: str, status: int = 400):
        super().__init__(message)
        self.message = message
        self.status = status


# ---------- 1. OTP generation ----------

def generate_otp() -> str:
    """Cryptographically secure numeric code, zero-padded (e.g. '004821')."""
    return f"{secrets.randbelow(10 ** OTP_LENGTH):0{OTP_LENGTH}d}"


def _normalize(email: str) -> str:
    return email.strip().lower()


def _hash(email: str, code: str) -> str:
    return hmac.new(
        settings.SECRET_KEY.encode(),
        f"{email}:{code}".encode(),
        hashlib.sha256,
    ).hexdigest()


# ---------- 2. Sending with Google Apps Script (sent from your Gmail) ----------

def _send_email(to: str, code: str) -> None:
    minutes = int(OTP_TTL.total_seconds() // 60)
    # requests follows the Apps Script 302 redirect automatically
    r = requests.post(
        settings.GAS_EXEC_URL,
        json={
            "secret": settings.GAS_SECRET,
            "to": to,
            "subject": "Your NextHire verification code",
            "html": (
                f"<p>Your NextHire verification code is "
                f"<strong style='font-size:20px;letter-spacing:2px'>{code}</strong></p>"
                f"<p>It expires in {minutes} minutes. "
                f"If you didn't request this, you can ignore this email.</p>"
            ),
        },
        timeout=20,
    )
    r.raise_for_status()
    # Your doPost returns "OK" on success and "Unauthorized" on a wrong secret
    if r.text.strip() != "OK":
        raise RuntimeError(f"Apps Script replied: {r.text[:200]}")


def send_otp(email: str) -> None:
    email = _normalize(email)
    now = timezone.now()

    # Cooldown so nobody can spam an inbox (or burn the daily Gmail quota)
    last = EmailOTP.objects.filter(email=email).order_by("-created_at").first()
    if last and now - last.created_at < RESEND_COOLDOWN:
        wait = int((RESEND_COOLDOWN - (now - last.created_at)).total_seconds()) + 1
        raise OTPError(f"Please wait {wait}s before requesting another code.", 429)

    code = generate_otp()

    # Only the newest code is valid
    EmailOTP.objects.filter(email=email, is_used=False).update(is_used=True)
    EmailOTP.objects.filter(email=email, is_verified=True).update(is_verified=False)
    otp = EmailOTP.objects.create(
        email=email,
        code_hash=_hash(email, code),
        expires_at=now + OTP_TTL,
    )

    try:
        _send_email(email, code)
    except Exception:
        logger.exception("Sending OTP email failed for %s", email)
        otp.delete()  # don't leave a code the user never received
        raise OTPError("Could not send the email. Please try again later.", 502)


# ---------- 3. Verification ----------

def verify_otp(email: str, code: str) -> None:
    """Returns None on success, raises OTPError otherwise."""
    email = _normalize(email)
    code = code.strip()
    error = None

    # Errors are recorded and raised AFTER the block, because raising inside
    # transaction.atomic() would roll back the attempt counter.
    with transaction.atomic():
        otp = (
            EmailOTP.objects.select_for_update()
            .filter(email=email, is_used=False, expires_at__gt=timezone.now())
            .order_by("-created_at")
            .first()
        )
        if otp is None:
            error = ("Invalid or expired code.", 400)
        elif otp.attempts >= MAX_ATTEMPTS:
            otp.is_used = True
            otp.save(update_fields=["is_used"])
            error = ("Too many attempts. Please request a new code.", 429)
        elif hmac.compare_digest(otp.code_hash, _hash(email, code)):
            otp.is_used = True  # single use
            otp.is_verified = True
            otp.save(update_fields=["is_used", "is_verified"])
        else:
            otp.attempts += 1
            otp.save(update_fields=["attempts"])
            error = ("Invalid or expired code.", 400)

    if error:
        raise OTPError(*error)