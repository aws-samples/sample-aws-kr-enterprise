"""Authorization for state-changing agent operations."""

from fastapi import HTTPException, Request

# Must match aws_cognito_user_group.admins in iac/modules/auth/main.tf.
ADMIN_GROUP = "platform-admins"


def require_admin(request: Request) -> None:
    """Allow only members of the admin group.

    Reads the claims CognitoAuthMiddleware verified; never a request value.
    """
    user = getattr(request.state, "user", None) or {}
    if ADMIN_GROUP not in (user.get("cognito:groups") or []):
        raise HTTPException(
            status_code=403, detail=f"Requires membership in the {ADMIN_GROUP} group"
        )
