"""
Enhanced Authentication Service for RAG LLM Template v2.0
JWT-based authentication with role management and multi-database support
"""

from typing import Optional, Dict, Any
from datetime import datetime, timedelta
from passlib.context import CryptContext
from jose import JWTError, jwt
from fastapi import HTTPException, status, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import uuid

from app.schema import UserCreate, UserResponse, UserLogin, Token, UserUpdate
from app.enums import UserRole
from app.exceptions import AuthenticationError, AuthorizationError, ValidationError
from app.logger import logger
from config import Settings

# Password hashing context
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# HTTP Bearer token scheme
security = HTTPBearer()


class AuthService:
    """Enhanced authentication service with multi-database support"""
    
    def __init__(
        self,
        secret_key: str,
        algorithm: str = "HS256",
        access_token_expire_minutes: int = 30,
        database_session=None
    ):
        self.secret_key = secret_key
        self.algorithm = algorithm
        self.access_token_expire_minutes = access_token_expire_minutes
        self.database_session = database_session
    
    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """Verify a password against its hash"""
        try:
            return pwd_context.verify(plain_password, hashed_password)
        except Exception as e:
            logger.error(f"Password verification error: {str(e)}")
            return False
    
    def get_password_hash(self, password: str) -> str:
        """Hash a password"""
        try:
            return pwd_context.hash(password)
        except Exception as e:
            logger.error(f"Password hashing error: {str(e)}")
            raise ValidationError("Failed to hash password")
    
    def create_access_token(self, data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
        """Create a JWT access token"""
        try:
            to_encode = data.copy()
            
            if expires_delta:
                expire = datetime.utcnow() + expires_delta
            else:
                expire = datetime.utcnow() + timedelta(minutes=self.access_token_expire_minutes)
            
            to_encode.update({"exp": expire, "iat": datetime.utcnow(), "jti": str(uuid.uuid4())})
            
            encoded_jwt = jwt.encode(to_encode, self.secret_key, algorithm=self.algorithm)
            return encoded_jwt
            
        except Exception as e:
            logger.error(f"Token creation error: {str(e)}")
            raise AuthenticationError("Failed to create access token")
    
    def verify_token(self, token: str) -> Dict[str, Any]:
        """Verify and decode a JWT token"""
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=[self.algorithm])
            return payload
            
        except jwt.ExpiredSignatureError:
            raise AuthenticationError("Token has expired", token_expired=True)
        except JWTError as e:
            logger.warning(f"JWT decode error: {str(e)}")
            raise AuthenticationError("Invalid token")
        except Exception as e:
            logger.error(f"Token verification error: {str(e)}")
            raise AuthenticationError("Token verification failed")
    
    async def get_user_by_username(self, username: str) -> Optional[UserResponse]:
        """Get user by username"""
        if not self.database_session:
            logger.warning("No database session available")
            return None
        
        try:
            #TODO:  Implementation TO query database for user
            logger.debug(f"Looking up user: {username}")
            return None
            
        except Exception as e:
            logger.error(f"Error getting user by username: {str(e)}")
            return None
    
    async def get_user_by_email(self, email: str) -> Optional[UserResponse]:
        """Get user by email"""
        if not self.database_session:
            logger.warning("No database session available")
            return None
        
        try:
            #TODO:  Implementation TO query database for user
            logger.debug(f"Looking up user by email: {email}")
            return None
            
        except Exception as e:
            logger.error(f"Error getting user by email: {str(e)}")
            return None
    
    async def get_user_by_id(self, user_id: int) -> Optional[UserResponse]:
        """Get user by ID"""
        if not self.database_session:
            logger.warning("No database session available")
            return None
        
        try:
            #TODO:  Implementation TO query database for user
            logger.debug(f"Looking up user by ID: {user_id}")
            return None
            
        except Exception as e:
            logger.error(f"Error getting user by ID: {str(e)}")
            return None
    
    async def authenticate_user(self, username_or_email: str, password: str) -> Optional[UserResponse]:
        """Authenticate user with username/email and password"""
        try:
            # Try to get user by username first
            user = await self.get_user_by_username(username_or_email)
            
            # If not found, try by email
            if not user:
                user = await self.get_user_by_email(username_or_email)
            
            if not user:
                logger.warning(f"User not found: {username_or_email}")
                return None
            
            # For now, since we don't have actual database implementation,
            # we'll create a mock user for demonstration
            mock_user = UserResponse(
                id=1,
                username="demo_user",
                email="demo@example.com",
                full_name="Demo User",
                role=UserRole.USER,
                is_active=True,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )
            
            # TODO:verify the password here
            # if not self.verify_password(password, user.hashed_password):
            #     return None
            
            logger.info(f"User authenticated successfully: {username_or_email}")
            return mock_user
            
        except Exception as e:
            logger.error(f"Authentication error: {str(e)}")
            return None
    
    async def create_user(self, user_data: UserCreate) -> UserResponse:
        """Create a new user"""
        try:
            existing_user = await self.get_user_by_username(user_data.username)
            if existing_user:
                raise ValidationError("Username already exists")
            
            existing_email = await self.get_user_by_email(user_data.email)
            if existing_email:
                raise ValidationError("Email already exists")
            
            hashed_password = self.get_password_hash(user_data.password)
            
            # Create user in database (placeholder implementation)
            new_user = UserResponse(
                id=999,  # Would be generated by database
                username=user_data.username,
                email=user_data.email,
                full_name=user_data.full_name,
                role=user_data.role,
                is_active=user_data.is_active,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )
            
            logger.info(f"Created new user: {user_data.username}")
            return new_user
            
        except ValidationError:
            raise
        except Exception as e:
            logger.error(f"User creation error: {str(e)}")
            raise ValidationError(f"Failed to create user: {str(e)}")
    
    async def update_user(self, user_id: int, user_data: UserUpdate) -> Optional[UserResponse]:
        """Update user information"""
        try:
            user = await self.get_user_by_id(user_id)
            if not user:
                return None
            
            # Update fields if provided
            update_data = user_data.dict(exclude_unset=True)
            
            if "username" in update_data:
                existing = await self.get_user_by_username(update_data["username"])
                if existing and existing.id != user_id:
                    raise ValidationError("Username already exists")
            
            if "email" in update_data:
                existing = await self.get_user_by_email(update_data["email"])
                if existing and existing.id != user_id:
                    raise ValidationError("Email already exists")
            
            # Update user in database (placeholder implementation)
            updated_user = UserResponse(
                **{**user.dict(), **update_data, "updated_at": datetime.utcnow()}
            )
            
            logger.info(f"Updated user: {user_id}")
            return updated_user
            
        except ValidationError:
            raise
        except Exception as e:
            logger.error(f"User update error: {str(e)}")
            raise ValidationError(f"Failed to update user: {str(e)}")
    
    async def delete_user(self, user_id: int) -> bool:
        """Delete a user"""
        try:
            # Check if user exists
            user = await self.get_user_by_id(user_id)
            if not user:
                return False
            
            # Delete user from database (placeholder implementation)
            logger.info(f"Deleted user: {user_id}")
            return True
            
        except Exception as e:
            logger.error(f"User deletion error: {str(e)}")
            return False
    
    async def update_last_login(self, user_id: int):
        """Update user's last login timestamp"""
        try:
            # Update last login in database (placeholder implementation)
            logger.debug(f"Updated last login for user: {user_id}")
            
        except Exception as e:
            logger.error(f"Error updating last login: {str(e)}")
    
    def check_permissions(self, user: UserResponse, required_role: UserRole) -> bool:
        """Check if user has required permissions"""
        role_hierarchy = {
            UserRole.VIEWER: 1,
            UserRole.USER: 2,
            UserRole.ADMIN: 3
        }
        
        user_level = role_hierarchy.get(user.role, 0)
        required_level = role_hierarchy.get(required_role, 0)
        
        return user_level >= required_level


# Global auth service instance (will be initialized in dependencies)
auth_service: Optional[AuthService] = None


def get_auth_service() -> AuthService:
    """Get the global auth service instance"""
    global auth_service
    if auth_service is None:
        from config import settings
        auth_service = AuthService(
            secret_key=settings.secret_key,
            algorithm=settings.algorithm,
            access_token_expire_minutes=settings.access_token_expire_minutes
        )
    return auth_service


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    auth_svc: AuthService = Depends(get_auth_service)
) -> UserResponse:
    """Get current authenticated user from JWT token"""
    
    credentials_exception = AuthenticationError("Could not validate credentials")
    
    try:
        # Verify token
        payload = auth_svc.verify_token(credentials.credentials)
        user_id: int = payload.get("sub")
        
        if user_id is None:
            raise credentials_exception
        
        # Get user from database
        user = await auth_svc.get_user_by_id(int(user_id))
        
        if user is None:
            raise credentials_exception
        
        return user
        
    except AuthenticationError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except Exception as e:
        logger.error(f"Error getting current user: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication failed",
            headers={"WWW-Authenticate": "Bearer"},
        )


async def get_current_active_user(
    current_user: UserResponse = Depends(get_current_user)
) -> UserResponse:
    """Get current active user (must be active)"""
    
    if not current_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Inactive user"
        )
    
    return current_user


def require_role(required_role: UserRole):
    """Dependency to require specific role"""
    
    def role_checker(
        current_user: UserResponse = Depends(get_current_active_user),
        auth_svc: AuthService = Depends(get_auth_service)
    ) -> UserResponse:
        
        if not auth_svc.check_permissions(current_user, required_role):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Insufficient permissions. Required role: {required_role.value}"
            )
        
        return current_user
    
    return role_checker


def require_admin():
    """Dependency to require admin role"""
    return require_role(UserRole.ADMIN)


def require_user():
    """Dependency to require user role or higher"""
    return require_role(UserRole.USER)


# Token verification helpers
async def verify_token_only(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    auth_svc: AuthService = Depends(get_auth_service)
) -> Dict[str, Any]:
    """Verify token without fetching user (for logout, etc.)"""
    
    try:
        payload = auth_svc.verify_token(credentials.credentials)
        return payload
        
    except AuthenticationError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
            headers={"WWW-Authenticate": "Bearer"},
        )


# Optional user dependency (doesn't require authentication)
async def get_optional_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(HTTPBearer(auto_error=False)),
    auth_svc: AuthService = Depends(get_auth_service)
) -> Optional[UserResponse]:
    """Get current user if authenticated, None otherwise"""
    
    if not credentials:
        return None
    
    try:
        payload = auth_svc.verify_token(credentials.credentials)
        user_id = payload.get("sub")
        
        if user_id:
            user = await auth_svc.get_user_by_id(int(user_id))
            return user if user and user.is_active else None
            
        return None
        
    except Exception:
        return None
