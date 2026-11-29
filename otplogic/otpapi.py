from ninja import Router, Schema
from ninja.errors import HttpError
from pydantic import EmailStr

from .otpservice import OTPError, send_otp, verify_otp

router = Router(tags=["auth"])


class SendOTPIn(Schema):
    email: EmailStr


class VerifyOTPIn(Schema):
    email: EmailStr
    code: str


class MessageOut(Schema):
    message: str


@router.post("/send-otp", response=MessageOut, auth=None)
def send_otp_view(request, payload: SendOTPIn):
    try:
        send_otp(payload.email)
    except OTPError as e:
        raise HttpError(e.status, e.message)
    return {"message": "OTP sent"}


@router.post("/verify-otp", response=MessageOut, auth=None)
def verify_otp_view(request, payload: VerifyOTPIn):
    try:
        verify_otp(payload.email, payload.code)
    except OTPError as e:
        raise HttpError(e.status, e.message)
    return {"message": "Email verified"}