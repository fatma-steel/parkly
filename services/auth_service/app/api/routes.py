from fastapi import APIRouter, Depends, Response
from py_common.auth import CurrentUser, get_current_user
from services.auth_service.app.dependencies import admin_user
from services.auth_service.app.db.repositories.users import UserRepository
from services.auth_service.app.schemas.auth import LoginRequest, LogoutResponse, RefreshRequest, RegisterRequest, RoleAssignRequest, TokenResponse, UserResponse
from services.auth_service.app.services.auth import AuthService

router = APIRouter(prefix="/auth", tags=["auth"])
service = AuthService(UserRepository())


@router.post("/register", response_model=UserResponse)
async def register(data: RegisterRequest):
    return await service.register(data)


@router.post("/login", response_model=TokenResponse)
async def login(data: LoginRequest):
    return await service.login(data)


@router.post("/refresh", response_model=TokenResponse)
async def refresh(data: RefreshRequest):
    return await service.refresh(data)


@router.post("/logout", response_model=LogoutResponse)
async def logout(data: RefreshRequest):
    """Revoke the supplied refresh token; idempotent for unknown tokens."""
    return await service.logout(data)


@router.get("/me", response_model=UserResponse)
async def me(user: CurrentUser = Depends(get_current_user)):
    return await service.me(user.id)


@router.get("/verify", status_code=204, include_in_schema=False)
async def verify_token(_: CurrentUser = Depends(get_current_user)) -> Response:
    """Nginx auth_request endpoint; a valid bearer token returns 204."""

    return Response(status_code=204)


@router.post("/users/{user_id}/roles", response_model=UserResponse, dependencies=[Depends(admin_user)])
async def assign_role(user_id: str, data: RoleAssignRequest):
    return await service.assign_role(user_id, data)


@router.get("/users", response_model=list[UserResponse], dependencies=[Depends(admin_user)])
async def list_users():
    return await service.list_users()

