"""Background trigger binding, separate from FCM and database adapters."""

from backend.api.transport import onDocumentCreated
from backend.domain.notifications.broker_updates import deliverBrokerUpdate
from backend.infrastructure.firebase.messaging import getMessaging
from backend.infrastructure.repositories.notifications import BrokerUpdateRepository
from backend.shared.compat import resolve


async def deliver(event):
    params = event["params"]
    await resolve(
        deliverBrokerUpdate(
            {"messaging": getMessaging(), "store": BrokerUpdateRepository()},
            params["brokerUid"],
            params["updateId"],
        )
    )


ENDPOINTS = {
    "sendBrokerUpdatePush": onDocumentCreated(
        {
            "document": "users/{brokerUid}/updates/{updateId}",
            "region": "asia-south1",
            "retry": True,
            "maxInstances": 3,
            "timeoutSeconds": 120,
        },
        deliver,
    )
}
