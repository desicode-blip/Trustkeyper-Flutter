"""Send only to independently verified broker contact channels."""
import asyncio
import os
import re

import httpx
from firebase_admin import auth


async def verified_contact(uid, profile, channel):
    try:
        user = await asyncio.to_thread(auth.get_user, uid)
    except auth.UserNotFoundError:
        return None
    if user.disabled or user.uid != uid:
        return None
    if channel == "sms":
        phone = user.phone_number
        if phone and phone == profile.get("phone") and re.fullmatch(r"\+91[6-9][0-9]{9}", phone):
            return phone[1:]
    if channel == "email" and user.email_verified and user.email:
        if user.email.casefold() == str(profile.get("email", "")).strip().casefold():
            return user.email
    return None


async def deliver(channel, address, event):
    if channel == "email":
        key = os.getenv("RESEND_API_KEY")
        if not key:
            return "unconfigured"
        url = "https://api.resend.com/emails"
        headers = {"Authorization": "Bearer " + key, "Idempotency-Key": "bank-verified/" + event}
        payload = {
            "from": "TrustKeyper <noreply@trustkeyper.com>", "to": [address],
            "subject": "Your TrustKeyper payout bank is verified",
            "text": ("Your bank account has been verified and added as your payout beneficiary. "
                     "You can now receive property agent payouts. Open Payments in TrustKeyper to see its status. "
                     "If you did not request this, contact TrustKeyper support immediately. "
                     "Never share an OTP or bank details by email."),
        }
    elif channel == "sms":
        key = os.getenv("MSG91_AUTH_KEY")
        template = os.getenv("MSG91_BANK_VERIFIED_TEMPLATE_ID")
        if not key or not template:
            return "unconfigured"
        url = "https://control.msg91.com/api/v5/flow"
        headers = {"authkey": key, "accept": "application/json"}
        payload = {"template_id": template, "short_url": "0", "recipients": [{"mobiles": address}]}
    else:
        return "invalid_channel"
    async with httpx.AsyncClient(timeout=5, follow_redirects=False) as client:
        response = await client.post(url, headers=headers, json=payload)
    if response.status_code == 429:
        return "retry"
    if response.status_code >= 500:
        return "uncertain" if channel == "sms" else "retry"
    if not response.is_success:
        return "rejected"
    body = response.json()
    if channel == "sms":
        return "accepted" if body.get("type") == "success" else "rejected"
    return "accepted" if body.get("id") else "retry"
