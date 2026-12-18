from backend.infrastructure.firebase.auth import getAuth


def account_identity():
    identity = getAuth()
    return {
        "read": identity["getUser"],
        "updateName": lambda uid, name: identity["updateUser"](
            uid, {"displayName": name}
        ),
        "disable": lambda uid: identity["updateUser"](uid, {"disabled": True}),
        "enable": lambda uid: identity["updateUser"](uid, {"disabled": False}),
        "revoke": identity["revokeRefreshTokens"],
    }


async def phone_for_user(uid):
    return (await getAuth()["getUser"](uid)).get("phoneNumber")
