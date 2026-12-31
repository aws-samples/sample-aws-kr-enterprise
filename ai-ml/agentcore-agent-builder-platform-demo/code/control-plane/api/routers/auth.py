"""Authentication routes: login, refresh token, current user.

There is no sign-up route: an administrator creates users in Cognito.
"""

import os
import logging

import boto3
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, EmailStr

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/auth", tags=["auth"])

REGION = os.environ.get("AWS_REGION", "us-west-2")
CLIENT_ID = os.environ.get("COGNITO_CLIENT_ID", "")
cognito = boto3.client("cognito-idp", region_name=REGION)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class RefreshRequest(BaseModel):
    refresh_token: str


@router.post("/login")
async def login(req: LoginRequest):
    """Authenticate and return JWT tokens."""
    try:
        result = cognito.initiate_auth(
            ClientId=CLIENT_ID,
            AuthFlow="USER_PASSWORD_AUTH",
            AuthParameters={
                "USERNAME": req.email,
                "PASSWORD": req.password,
            },
        )
        auth_result = result.get("AuthenticationResult", {})
        return {
            "access_token": auth_result.get("AccessToken"),
            "id_token": auth_result.get("IdToken"),
            "refresh_token": auth_result.get("RefreshToken"),
            "expires_in": auth_result.get("ExpiresIn"),
            "token_type": "Bearer",
        }
    except cognito.exceptions.NotAuthorizedException:
        raise HTTPException(status_code=401, detail="Invalid email or password")
    except cognito.exceptions.UserNotConfirmedException:
        raise HTTPException(
            status_code=403,
            detail="Account not confirmed. Contact your administrator.",
        )
    except Exception as e:
        logger.error(f"Login error: {e}")
        raise HTTPException(status_code=500, detail="Login failed")


@router.post("/refresh")
async def refresh_token(req: RefreshRequest):
    """Refresh access token using refresh token."""
    try:
        result = cognito.initiate_auth(
            ClientId=CLIENT_ID,
            AuthFlow="REFRESH_TOKEN_AUTH",
            AuthParameters={
                "REFRESH_TOKEN": req.refresh_token,
            },
        )
        auth_result = result.get("AuthenticationResult", {})
        return {
            "access_token": auth_result.get("AccessToken"),
            "id_token": auth_result.get("IdToken"),
            "expires_in": auth_result.get("ExpiresIn"),
            "token_type": "Bearer",
        }
    except cognito.exceptions.NotAuthorizedException:
        raise HTTPException(status_code=401, detail="Invalid refresh token")
    except Exception as e:
        logger.error(f"Refresh error: {e}")
        raise HTTPException(status_code=500, detail="Token refresh failed")


@router.get("/me")
async def get_current_user(request: Request):
    """Get current authenticated user info.

    Authenticated route: the Cognito middleware verifies the Bearer token and
    populates request.state.user before this handler runs.
    """
    user = getattr(request.state, "user", None)
    if user:
        return {
            "email": user.get("email", ""),
            "sub": user.get("sub", ""),
        }
    raise HTTPException(status_code=401, detail="Not authenticated")
