from backend.infrastructure.firebase.auth import getAuth
from backend.shared.compat import DomainError


def account_identity():
    identity = getAuth()

    async def delete(uid):
        try:
            await identity["deleteUser"](uid)
        except DomainError as error:
            if error.code != "auth/user-not-found":  # A retry after the last step.
                raise

    return {
        "read": identity["getUser"],
        "updateName": lambda uid, name: identity["updateUser"](
            uid, {"displayName": name}
        ),
        "disable": lambda uid: identity["updateUser"](uid, {"disabled": True}),
        "enable": lambda uid: identity["updateUser"](uid, {"disabled": False}),
        "revoke": identity["revokeRefreshTokens"],
        "delete": delete,
    }


async def phone_for_user(uid):
    return (await getAuth()["getUser"](uid)).get("phoneNumber")
