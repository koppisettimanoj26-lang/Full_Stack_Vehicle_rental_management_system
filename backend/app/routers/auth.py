from typing import Annotated
from fastapi import APIRouter,HTTPException
from mysql.connector import Error,IntegrityError,errorcode
from pydantic import BaseModel, Field, ConfigDict,EmailStr,StringConstraints
from pwdlib import PasswordHash
from database import Database
import hmac
import secrets
import logging
import os
import smtplib
import ssl
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage


router = APIRouter(prefix="/auth",tags = ["Auth"])
password_hasher = PasswordHash.recommended()
logger = logging.getLogger("uvicorn.error")

#now otp validation

OTP_LIFETIME = timedelta(minutes=5)
OTP_RESEND = timedelta(seconds=60)
OTP_MAX_ATTEMPTS = 5
SEND_OTP_RESPONSE = {
    "message":"OTP sent succesfully"
}

class RegisterInput(BaseModel):
    model_config = ConfigDict(extra = "forbid")
    name : Annotated[str,
                     StringConstraints(
                         strip_whitespace=True,min_length=2,
                         max_length=50
                     ),]
    email : Annotated[EmailStr,Field(max_length=254)]
    password: str = Field(min_length=8,max_length=50)

class RegisteredUser(BaseModel):
    id: int
    name : str
    email : EmailStr
    is_verified : bool

class OTPRequest(BaseModel):
    email: Annotated[EmailStr, Field(max_length=254)]

class VerifyOTPInput(BaseModel):
    email: EmailStr
    otp: str = Field(pattern=r"^[0-9]{6}$") 

class LoginInput(BaseModel):
    email: EmailStr
    password: str = Field(min_length = 8, max_length=16)

class UserOutput(BaseModel):
    id: int
    name: str
    email: EmailStr
    role: str
    is_verified: bool


@contextmanager
def transaction(db):
    db.start_transaction()

    try:
        with db.cursor(dictionary=True) as cursor:
            yield cursor

        db.commit()
    except Exception:
        db.rollback()
        raise

def utc_now():
    return datetime.now(timezone.utc).replace(
        tzinfo = None,
        microsecond=0
    )

def hash_otp(user_id:int, otp:str) -> str:
    secret = os.getenv("OTP_SECRET").strip()
    if not secret:
        logger.error("OTP_SECRET is missing")
        raise HTTPException(status_code=503,
                            detail="Email verification is not available")
    return hmac.digest(
        secret.encode("utf-8"),
        f"{user_id}:{otp}".encode("utf-8"),
        "sha256",
    ).hex()


def send_otp_email(email:str,otp:str):
    host = os.getenv("SMTP_HOST").strip()
    port = os.getenv("SMTP_PORT").strip()
    username = os.getenv("SMTP_EMAIL").strip()
    password = "".join(os.getenv("SMTP_APP_PASSWORD").split())

    setting = {
        "SMTP_HOST": host,
        "SMTP_PORT" : port,
        "SMTP_EMAIL": username,
        "SMTP_APP_PASSWORD": password
    }

    missing = [
        name for name, value in setting.items()
        if not value
    ]

    if missing:
        raise ValueError(
            f"Missing SMTP settings: {','.join(missing)}"
        )

    message = EmailMessage()
    message["From"] = username
    message["To"] = email
    message["Subject"] = "Taj Travels - Email verification"

    message.set_content(
        f"Hello,\n\n"
        f"Your TAJ TRAVELS verification code is {otp}.\n\n"
        f"This OTP expires in 5 minutes.\n"
        f"Do not share this OTP with anyone.\n\n"
        f"Regards,\n"
        f"TAJ TRAVELS Team" 
    )

    with smtplib.SMTP(host,int(port),timeout=15) as smtp:
        smtp.starttls(
            context= ssl.create_default_context()
        )
        smtp.login(username, password)
        smtp.send_message(message)

@router.post("/register",response_model= RegisteredUser,
             status_code=201)
def register(user:RegisterInput,db:Database):
    email = user.email.lower()
    hashed_password = password_hasher.hash(user.password)
    try:
        with db.cursor() as cursor:
            cursor.execute(
                """Insert into users(name,email,password_hash)
                values(%s,%s,%s)""",(user.name,email,hashed_password)
            )
            result = RegisteredUser(
                id = cursor.lastrowid,
                name = user.name,
                email = email,
                is_verified=False
            )
        db.commit()
    except IntegrityError as exe:
        db.rollback()
        if exec.errno == errorcode.ER_DUP_ENTRY:
            raise HTTPException(
                status_code = 409,
                detail = "An account with this mail already exists"
            ) from exe
    except Error:
        db.rollback()
        raise
    return result

@router.post("/send-otp")
def send_otp(payload: OTPRequest,db:Database):
    email = str(payload.email).lower()
    with transaction(db) as cursor:
        cursor.execute(
            """SELECT id, is_verified, otp_sent_at
            from users
            where email = %s
            FOR UPDATE""",(email,)
        )

        user = cursor.fetchone()

        if user is None or user["is_verified"]:
            return SEND_OTP_RESPONSE

        now = utc_now()
        sent_at = user["otp_sent_at"]
        if (
            sent_at is not None
            and now < sent_at + OTP_RESEND
        ):
            return SEND_OTP_RESPONSE
        otp = f"{secrets.randbelow(1_000_000):06d}"

        otp_hash = hash_otp(user["id"],otp)

        cursor.execute(
            """UPDATE users
            SET otp_hash = %s,
            otp_sent_at = %s,
            otp_expires_at = %s,
            otp_attempts = 0
            where id = %s""",
            (otp_hash,now,now+OTP_LIFETIME,user["id"])
        )

        try:
            send_otp_email(email,otp)
        except(OSError,ValueError,smtplib.SMTPException) as exc:
            logger.exception(
                "OTP delivery failed for the user ID %s",
                user["id"]
            )

            raise HTTPException(
                status_code=502,
                detail = "Could not send verification email"
            )from exc
    return SEND_OTP_RESPONSE

@router.post("/verify-otp")
def verify_otp(payload: VerifyOTPInput, db:Database):
    email = str(payload.email).lower()
    with transaction(db) as cursor:
        cursor.execute(
            """SELECT id, is_verified,otp_hash,otp_attempts,otp_expires_at
            From users
            where email = %s
            For Update""",
            (email,)
        )

        user = cursor.fetchone()

        if(user is None or user["is_verified"] or not user["otp_hash"]):
            raise HTTPException(
                status_code=400,
                detail = "Invalid or expired verification"
            )

        expires_at = user["otp_expires_at"]

        if(expires_at is None or utc_now() >= expires_at):
            raise HTTPException(
                status_code=400,
                detail = "OTP Expired. Request new one"
            )

        if user["otp_attempts"] >= OTP_MAX_ATTEMPTS:
            raise HTTPException(
                status_code=429,
                detail = "Too many attempts"
            )

        entered_hash = hash_otp(user["id"],payload.otp)

        matches = hmac.compare_digest(
            user["otp_hash"],
            entered_hash
        )

        if matches:
            cursor.execute(
                """UPDATE users
                set is_verified = 1,
                otp_hash = Null,
                otp_sent_at = Null,
                otp_expires_at = Null,
                otp_attempts = 0
                where id = %s""",
                (user["id"],)
            )

        else:
            cursor.execute(
                """
                UPDATE users
                set otp_attempts = otp_attempts + 1
                where id = %s""",
                (user["id"],)
            )
    if not matches:
        raise HTTPException(
            status_code=400,
            datail = "Incorrect verification"
        )

    return{"Message": "Email verified successfully",
           "is_verified" : True}

@router.post("/login",response_model=UserOutput)
def login(payload: LoginInput,db:Database):
    email = str(payload.email).lower()

    with db.cursor(dictionary=True) as cursor:
        cursor.execute(
            """SELECT id,
            name,
            email,
            password_hash,
            role,
            is_verified
            From users
            where email = %s""",
            (email,)
        )

        user = cursor.fetchone()

        if(
            user is None or not password_hasher.verify(
                payload.password,
                user["password_hash"]
            )
        ):
            raise HTTPException(
                status_code=401,
                detail = "Invalid email or password"
            )

        if not user["is_verified"]:
            raise HTTPException(
                status_code=403,
                detail = "Verify your email before login"
            )

        return UserOutput(
            id = user["id"],
            name = user["name"],
            email = user["email"],
            role=user["role"],
            is_verified=True
        )
    