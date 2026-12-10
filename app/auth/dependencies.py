from typing import Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.auth.auth_service import AuthService
from app.schema import UserResponse
from app.enums import UserRole
from app.exceptions import AuthenticationError, AuthorizationError


# HTTP Bearer token scheme
security = HTTPBearer()


async def get_auth_service() -> AuthService:
    """Get auth service instance"""
    from app.dependencies import get_auth_service
    return get_auth_service()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    auth_service: AuthService = Depends(get_auth_service)
) -> UserResponse:
    """Get current authenticated user"""
    try:
        user = await auth_service.get_current_user(credentials.credentials)
        return user
    except AuthenticationError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e),
            headers={"WWW-Authenticate": "Bearer"},
        )


async def get_current_active_user(
    current_user: UserResponse = Depends(get_current_user)
) -> UserResponse:
    """Get current active user"""
    if not current_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Inactive user"
        )
    return current_user


def require_role(required_role: UserRole):
    """Dependency factory to require specific user role"""
    async def check_role(
        current_user: UserResponse = Depends(get_current_active_user),
        auth_service: AuthService = Depends(get_auth_service)
    ) -> UserResponse:
        try:
            await auth_service.require_permission(current_user, required_role)
            return current_user
        except AuthorizationError as e:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=str(e)
            )
    
    return check_role


def require_admin():
    """Dependency to require admin role"""
    return require_role(UserRole.ADMIN)


def require_user():
    """Dependency to require user role or higher"""
    return require_role(UserRole.USER)


async def get_optional_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    auth_service: AuthService = Depends(get_auth_service)
) -> Optional[UserResponse]:
    """Get current user if token is provided, None otherwise"""
    if not credentials:
        return None
    
    try:
        user = await auth_service.get_current_user(credentials.credentials)
        return user if user.is_active else None
    except AuthenticationError:
        return None


def require_resource_owner(resource_owner_id_field: str = "user_id"):
    """Dependency factory to require resource ownership"""
    async def check_ownership(
        current_user: UserResponse = Depends(get_current_active_user),
        auth_service: AuthService = Depends(get_auth_service)
    ):
        # This is a placeholder - the actual resource owner ID would need to be
        # extracted from path parameters or request body in the actual endpoint
        # For now, just return the current user
        return current_user
    
    return check_ownership
