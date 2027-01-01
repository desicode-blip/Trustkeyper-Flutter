"""infrastructure / firebase / messaging: one infrastructure responsibility."""

import asyncio
import time
from firebase_admin import messaging
from backend.shared.compat import async_function


@async_function
async def _send_multicast(payload, *_):
    notification = payload.get("notification", {})
    android = payload.get("android", {})
    bank = payload.get("data", {}).get("category") == "bank_verified"
    # Use an OS-displayed notification with a short lifetime on both platforms.
    message = messaging.MulticastMessage(
        tokens=payload["tokens"],
        data=payload.get("data"),
        notification=messaging.Notification(
            title=notification.get("title"), body=notification.get("body")
        ),
        apns=messaging.APNSConfig(headers={
            "apns-push-type": "alert", "apns-priority": "10",
            "apns-expiration": str(int(time.time()) + 3600),
            "apns-collapse-id": android["notification"]["tag"],
        } if bank else None, payload=messaging.APNSPayload(
            # Without a sound an iPhone shows the alert silently.
            aps=messaging.Aps(sound="default"))),
        android=messaging.AndroidConfig(
            ttl=3600 if bank else None,
            priority=android.get("priority"),
            notification=messaging.AndroidNotification(
                tag=android.get("notification", {}).get("tag"), sound="default"
            ),
        ),
    )
    result = await asyncio.to_thread(messaging.send_each_for_multicast, message)
    return {
        "responses": [
            {
                "success": entry.success,
                "error": {"code": _messaging_code(entry.exception)}
                if entry.exception
                else None,
            }
            for entry in result.responses
        ]
    }


def _messaging_code(error):
    if isinstance(error, messaging.UnregisteredError):
        return "messaging/registration-token-not-registered"
    detail = str(error).lower()
    if (
        getattr(error, "code", None) == "INVALID_ARGUMENT"
        and "registration token" in detail
        and "not a valid" in detail
    ):
        return "messaging/invalid-registration-token"
    return "messaging/internal-error"


def getMessaging(*_):
    return {"sendEachForMulticast": _send_multicast}
