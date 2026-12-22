"""Office switches for one broker, read inside the transaction they protect."""

MONEY_PAUSED = "Money for this broker is paused by the TrustKeyper office."
BOOKINGS_STOPPED = "This home is not taking visits right now."


def broker_path(uid):
    return f"tk2AdminBrokers/{uid}"


async def switched_on(tx, uid, name):
    """Call before the transaction's first write."""
    saved = await tx.get(broker_path(uid)) if uid else None
    return isinstance(saved, dict) and saved.get(name) is True


async def money_paused(tx, uid):
    return await switched_on(tx, uid, "moneyPaused")


async def bookings_stopped(tx, uid):
    return await switched_on(tx, uid, "bookingsStopped")
