from fastapi import APIRouter, Depends, status

from backend.schemas.auth import AuthResponse, LoginRequest, SignupRequest, UserPublic
from backend.schemas.common import ErrorResponse
from backend.services.auth_service import (
    authenticate_user,
    create_access_token,
    get_current_user,
    signup_user,
)
from backend.services.rate_limiter import auth_rate_limiter

router = APIRouter(
    prefix="/api/auth",
    tags=["Authentication"],
    dependencies=[Depends(auth_rate_limiter)],
)


@router.post(
    "/signup",
    response_model=AuthResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create New User Account",
    description="Registers a new user with scrypt-hashed password and issues a signed JWT access token (rate limited: 5 req/min).",
    responses={
        201: {"description": "User registered and authenticated", "model": AuthResponse},
        409: {"description": "Email already registered", "model": ErrorResponse},
        429: {"description": "Rate limit exceeded (5 req/min)", "model": ErrorResponse},
    },
)
async def signup(payload: SignupRequest):
    user = signup_user(
        name=payload.name,
        email=payload.email,
        password=payload.password,
    )
    access_token, expires_in = create_access_token(user)
    return AuthResponse(
        success=True,
        access_token=access_token,
        token_type="bearer",
        expires_in=expires_in,
        user=UserPublic(**user),
    )


@router.post(
    "/login",
    response_model=AuthResponse,
    status_code=status.HTTP_200_OK,
    summary="Sign In with Email and Password",
    description="Authenticates an existing user and returns a JWT bearer token (rate limited: 5 req/min).",
    responses={
        200: {"description": "Login successful", "model": AuthResponse},
        401: {"description": "Invalid credentials", "model": ErrorResponse},
        429: {"description": "Rate limit exceeded (5 req/min)", "model": ErrorResponse},
    },
)
async def login(payload: LoginRequest):
    user = authenticate_user(email=payload.email, password=payload.password)
    access_token, expires_in = create_access_token(user)
    return AuthResponse(
        success=True,
        access_token=access_token,
        token_type="bearer",
        expires_in=expires_in,
        user=UserPublic(**user),
    )


@router.get(
    "/me",
    response_model=UserPublic,
    status_code=status.HTTP_200_OK,
    summary="Get Current Authenticated User",
    description="Returns profile information for the currently signed-in JWT user.",
    responses={
        200: {"description": "Authenticated user profile", "model": UserPublic},
        401: {"description": "Missing or invalid JWT token", "model": ErrorResponse},
        429: {"description": "Rate limit exceeded (5 req/min)", "model": ErrorResponse},
    },
)
async def get_me(current_user: dict = Depends(get_current_user)):
    return UserPublic(**current_user)
