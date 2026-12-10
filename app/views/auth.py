"""
Enhanced Authentication Endpoints for RAG LLM Template v2.0
User registration, login, and profile management
"""

from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from fastapi.security import HTTPAuthorizationCredentials
from typing import List
from datetime import datetime, timedelta

from app.auth.auth_service import (
    AuthService,
    get_auth_service,
    get_current_user,
    get_current_active_user,
    require_admin,
    verify_token_only
)
from app.schema import (
    UserCreate,
    UserResponse,
    UserLogin,
    Token,
    UserUpdate
)
from app.enums import UserRole
from app.exceptions import AuthenticationError, ValidationError
from app.logger import logger, log_performance
from config import Settings

router = APIRouter()


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register_user(
    user_data: UserCreate,
    background_tasks: BackgroundTasks,
    auth_service: AuthService = Depends(get_auth_service)
):
    """
    Register a new user
    
    Creates a new user account with the provided information.
    Passwords must meet security requirements.
    """
    
    try:
        logger.info(f"Registration attempt for username: {user_data.username}")
        
        # Create user
        new_user = await auth_service.create_user(user_data)
        
        # Log registration in background
        background_tasks.add_task(
            log_performance,
            "user_registration",
            0.0,  # No timing for this operation
            username=user_data.username,
            email=user_data.email,
            role=user_data.role.value
        )
        
        logger.info(f"User registered successfully: {new_user.username} (ID: {new_user.id})")
        return new_user
        
    except ValidationError as e:
        logger.warning(f"Registration validation error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Registration error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Registration failed"
        )


@router.post("/login", response_model=Token)
async def login_user(
    user_credentials: UserLogin,
    background_tasks: BackgroundTasks,
    auth_service: AuthService = Depends(get_auth_service)
):
    """
    Authenticate user and return access token
    
    Accepts username or email with password.
    Returns JWT access token for authenticated requests.
    """
    
    try:
        logger.info(f"Login attempt for: {user_credentials.username_or_email}")
        
        # Authenticate user
        user = await auth_service.authenticate_user(
            user_credentials.username_or_email,
            user_credentials.password
        )
        
        if not user:
            logger.warning(f"Failed login attempt for: {user_credentials.username_or_email}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect username/email or password",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        if not user.is_active:
            logger.warning(f"Login attempt for inactive user: {user.username}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Inactive user account"
            )
        
        # Create access token
        access_token_expires = timedelta(minutes=auth_service.access_token_expire_minutes)
        access_token = auth_service.create_access_token(
            data={"sub": str(user.id), "username": user.username, "role": user.role.value},
            expires_delta=access_token_expires
        )
        
        # Update last login in background
        background_tasks.add_task(auth_service.update_last_login, user.id)
        
        # Log successful login
        background_tasks.add_task(
            log_performance,
            "user_login",
            0.0,
            username=user.username,
            user_id=user.id,
            role=user.role.value
        )
        
        logger.info(f"User logged in successfully: {user.username} (ID: {user.id})")
        
        return Token(
            access_token=access_token,
            token_type="bearer",
            expires_in=auth_service.access_token_expire_minutes * 60,
            user=user
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Login error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Login failed"
        )


@router.post("/logout")
async def logout_user(
    token_data: dict = Depends(verify_token_only)
):
    """
    Logout user (invalidate token)
    
    In a production system, you would maintain a token blacklist.
    For now, this is a placeholder that confirms token validity.
    """
    
    try:
        user_id = token_data.get("sub")
        username = token_data.get("username")
        
        logger.info(f"User logged out: {username} (ID: {user_id})")
        
        return {
            "message": "Successfully logged out",
            "logged_out_at": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Logout error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Logout failed"
        )


@router.get("/me", response_model=UserResponse)
async def get_current_user_profile(
    current_user: UserResponse = Depends(get_current_active_user)
):
    """
    Get current user's profile information
    
    Returns the authenticated user's profile data.
    """
    
    logger.debug(f"Profile request for user: {current_user.username}")
    return current_user


@router.put("/me", response_model=UserResponse)
async def update_current_user_profile(
    user_update: UserUpdate,
    current_user: UserResponse = Depends(get_current_active_user),
    auth_service: AuthService = Depends(get_auth_service)
):
    """
    Update current user's profile information
    
    Users can update their own profile information.
    Some fields may require admin privileges to modify.
    """
    
    try:
        # Prevent users from changing their own role (admin only)
        if user_update.role is not None and current_user.role != UserRole.ADMIN:
            logger.warning(f"User {current_user.username} attempted to change their role")
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cannot modify your own role"
            )
        
        # Update user
        updated_user = await auth_service.update_user(current_user.id, user_update)
        
        if not updated_user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        logger.info(f"User profile updated: {current_user.username}")
        return updated_user
        
    except HTTPException:
        raise
    except ValidationError as e:
        logger.warning(f"Profile update validation error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Profile update error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Profile update failed"
        )


@router.delete("/me")
async def delete_current_user_account(
    current_user: UserResponse = Depends(get_current_active_user),
    auth_service: AuthService = Depends(get_auth_service)
):
    """
    Delete current user's account
    
    This is a destructive operation that cannot be undone.
    """
    
    try:
        success = await auth_service.delete_user(current_user.id)
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        logger.info(f"User account deleted: {current_user.username} (ID: {current_user.id})")
        
        return {
            "message": "Account deleted successfully",
            "deleted_at": datetime.utcnow().isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Account deletion error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Account deletion failed"
        )


# Admin-only endpoints
@router.get("/users", response_model=List[UserResponse])
async def list_users(
    limit: int = 20,
    offset: int = 0,
    current_user: UserResponse = Depends(require_admin()),
    auth_service: AuthService = Depends(get_auth_service)
):
    """
    List all users (Admin only)
    
    Returns a paginated list of all users in the system.
    """
    
    try:
        # Implementation would query database for users
        # For now, return empty list
        logger.info(f"Admin {current_user.username} requested user list")
        
        return []
        
    except Exception as e:
        logger.error(f"Error listing users: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve users"
        )


@router.get("/users/{user_id}", response_model=UserResponse)
async def get_user_by_id(
    user_id: int,
    current_user: UserResponse = Depends(require_admin()),
    auth_service: AuthService = Depends(get_auth_service)
):
    """
    Get user by ID (Admin only)
    
    Returns detailed information about a specific user.
    """
    
    try:
        user = await auth_service.get_user_by_id(user_id)
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        logger.info(f"Admin {current_user.username} requested user {user_id}")
        return user
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting user {user_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve user"
        )


@router.put("/users/{user_id}", response_model=UserResponse)
async def update_user_by_id(
    user_id: int,
    user_update: UserUpdate,
    current_user: UserResponse = Depends(require_admin()),
    auth_service: AuthService = Depends(get_auth_service)
):
    """
    Update user by ID (Admin only)
    
    Allows administrators to update any user's information.
    """
    
    try:
        updated_user = await auth_service.update_user(user_id, user_update)
        
        if not updated_user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        logger.info(f"Admin {current_user.username} updated user {user_id}")
        return updated_user
        
    except HTTPException:
        raise
    except ValidationError as e:
        logger.warning(f"Admin user update validation error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error updating user {user_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update user"
        )


@router.delete("/users/{user_id}")
async def delete_user_by_id(
    user_id: int,
    current_user: UserResponse = Depends(require_admin()),
    auth_service: AuthService = Depends(get_auth_service)
):
    """
    Delete user by ID (Admin only)
    
    Allows administrators to delete any user account.
    """
    
    try:
        # Prevent admin from deleting themselves
        if user_id == current_user.id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot delete your own account"
            )
        
        success = await auth_service.delete_user(user_id)
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        logger.info(f"Admin {current_user.username} deleted user {user_id}")
        
        return {
            "message": "User deleted successfully",
            "deleted_user_id": user_id,
            "deleted_at": datetime.utcnow().isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting user {user_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete user"
        )


@router.post("/verify-token")
async def verify_token(
    token_data: dict = Depends(verify_token_only)
):
    """
    Verify token validity
    
    Returns token information if valid.
    """
    
    try:
        return {
            "valid": True,
            "user_id": token_data.get("sub"),
            "username": token_data.get("username"),
            "role": token_data.get("role"),
            "expires_at": datetime.fromtimestamp(token_data.get("exp", 0)).isoformat(),
            "issued_at": datetime.fromtimestamp(token_data.get("iat", 0)).isoformat(),
            "token_id": token_data.get("jti")
        }
        
    except Exception as e:
        logger.error(f"Token verification error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Token verification failed"
        )


@router.post("/refresh-token", response_model=Token)
async def refresh_token(
    current_user: UserResponse = Depends(get_current_active_user),
    auth_service: AuthService = Depends(get_auth_service)
):
    """
    Refresh access token
    
    Generates a new access token for the authenticated user.
    """
    
    try:
        # Create new access token
        access_token_expires = timedelta(minutes=auth_service.access_token_expire_minutes)
        access_token = auth_service.create_access_token(
            data={"sub": str(current_user.id), "username": current_user.username, "role": current_user.role.value},
            expires_delta=access_token_expires
        )
        
        logger.info(f"Token refreshed for user: {current_user.username}")
        
        return Token(
            access_token=access_token,
            token_type="bearer",
            expires_in=auth_service.access_token_expire_minutes * 60,
            user=current_user
        )
        
    except Exception as e:
        logger.error(f"Token refresh error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Token refresh failed"
        )


@router.get("/permissions")
async def get_user_permissions(
    current_user: UserResponse = Depends(get_current_active_user)
):
    """
    Get current user's permissions
    
    Returns information about what the user can and cannot do.
    """
    
    permissions = {
        "user_id": current_user.id,
        "role": current_user.role.value,
        "permissions": {
            "can_chat": True,
            "can_upload_documents": current_user.role in [UserRole.USER, UserRole.ADMIN],
            "can_manage_own_documents": current_user.role in [UserRole.USER, UserRole.ADMIN],
            "can_view_all_users": current_user.role == UserRole.ADMIN,
            "can_manage_all_users": current_user.role == UserRole.ADMIN,
            "can_manage_system": current_user.role == UserRole.ADMIN,
            "can_switch_providers": current_user.role == UserRole.ADMIN,
            "can_view_system_metrics": current_user.role == UserRole.ADMIN
        },
        "role_hierarchy": {
            "viewer": 1,
            "user": 2,
            "admin": 3
        },
        "current_level": {
            "viewer": 1,
            "user": 2,
            "admin": 3
        }.get(current_user.role.value, 0)
    }
    
    return permissions
