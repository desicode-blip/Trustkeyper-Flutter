"""infrastructure / firebase / auth: one infrastructure responsibility."""

import asyncio
from functools import partial
from firebase_admin import auth
from backend.shared.compat import DomainError, UNDEFINED, async_function


def _auth_user(value):
    return {
        "uid": value.uid,
        "email": value.email,
        "emailVerified": value.email_verified,
        "phoneNumber": value.phone_number,
        "displayName": value.display_name,
        "disabled": value.disabled,
        "customClaims": value.custom_claims or {},
        "providerData": [
            {"providerId": p.provider_id, "uid": p.uid} for p in value.provider_data
        ],
    }


def _auth_options(values):
    names = {
        "displayName": "display_name",
        "emailVerified": "email_verified",
        "phoneNumber": "phone_number",
        "photoURL": "photo_url",
    }
    return {names.get(key, key): value for key, value in values.items()}


@async_function
async def _auth_call(operation, *args):
    try:
        if operation == "getUser":
            return _auth_user(await asyncio.to_thread(auth.get_user, *args))
        if operation == "getUserByEmail":
            return _auth_user(await asyncio.to_thread(auth.get_user_by_email, *args))
        if operation == "createUser":
            return _auth_user(
                await asyncio.to_thread(auth.create_user, **_auth_options(args[0]))
            )
        if operation == "updateUser":
            return _auth_user(
                await asyncio.to_thread(
                    auth.update_user, args[0], **_auth_options(args[1])
                )
            )
        if operation == "createCustomToken":
            token = await asyncio.to_thread(auth.create_custom_token, *args)
            return token.decode("utf-8") if isinstance(token, bytes) else token
        if operation == "revokeRefreshTokens":
            await asyncio.to_thread(auth.revoke_refresh_tokens, *args)
            return UNDEFINED
        if operation == "deleteUser":
            await asyncio.to_thread(auth.delete_user, *args)
            return UNDEFINED
        raise ValueError("Unsupported identity operation")
    except auth.UserNotFoundError as error:
        raise DomainError("auth/user-not-found", "Identity not found.") from error
    except auth.EmailAlreadyExistsError as error:
        raise DomainError(
            "auth/email-already-exists", "Identity already exists."
        ) from error
    except auth.PhoneNumberAlreadyExistsError as error:
        raise DomainError(
            "auth/phone-number-already-exists", "Identity already exists."
        ) from error


async def list_logins(limit):
    """Facts about every login, and whether some were left out. None when this server may not read logins."""
    def work():
        rows, page = [], auth.list_users()
        while page and len(rows) <= limit:
            rows += [{"id": user.uid, "email": user.email or "", "phone": user.phone_number or "", "name": user.display_name or "",
                      "disabled": user.disabled, "createdMs": user.user_metadata.creation_timestamp or 0,
                      "lastSeenMs": user.user_metadata.last_sign_in_timestamp or 0} for user in page.users]
            page = page.get_next_page()
        return rows[:limit], len(rows) > limit
    try:
        return await asyncio.to_thread(work)
    except auth.InsufficientPermissionError:
        return None


def getAuth(*_):
    return {
        name: partial(_auth_call, name)
        for name in [
            "getUser",
            "getUserByEmail",
            "createUser",
            "updateUser",
            "createCustomToken",
            "revokeRefreshTokens",
            "deleteUser",
        ]
    }
