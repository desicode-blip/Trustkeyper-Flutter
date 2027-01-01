"""Owner sign-up links made by the TrustKeyper team for a broker.

Same link and same record (tk2Invites) as "Send link to owner" in the broker
app. The address holds a random id, never a broker code: whose customer the
owner is stays in the record, which only the server and that broker can write.
"""

import base64
import json
import re
import secrets
import string

from backend.domain.admin.portal import AdminPortal, document_id, require, words
from backend.domain.admin.rows import digest, listed, ms, record, text

PHONE = re.compile(r"[+][1-9][0-9]{7,14}")
EMAIL = re.compile(r"[^@\s]+@[^@\s]+[.][^@\s]+")
ASKS = ("house", "papers")
# 20 random letters, as Firestore makes them in the app: nobody can guess a link.
LETTERS = string.ascii_letters + string.digits


def recipient_of(value):
    """Phone with its country code, or a small-letter email: what the rules compare with the login."""
    value = text(value).lower()
    if "@" in value:
        require(len(value) <= 254 and EMAIL.fullmatch(value), "Check the owner's email.")
        return value
    digits = re.sub(r"[^0-9]", "", value)
    phone = "+" + ("91" + digits if not value.startswith("+") and len(digits) == 10 else digits)
    require(PHONE.fullmatch(phone), "Check the owner's phone number.")
    return phone


def link_of(site, invite_id, name, recipient, ask):
    """The app's own link (tk2OwnerLink): name and contact fill the owner's login.
    `ak` only picks the words on the first page; the record decides what is asked."""
    who = json.dumps({"yn": name, "yc": recipient, **({"ak": ask} if ask != "house" else {})}, ensure_ascii=False, separators=(",", ":"))
    pack = base64.b32encode(who.encode()).decode().rstrip("=").lower()
    return f"{site}#i-{invite_id}-{pack}"


def owner_papers(uid, invites):
    """Papers owners sent from their link, in the shape of rows.papers."""
    rows = []
    for invite in invites:
        if invite.get("brokerUid") != uid:
            continue
        prefix = f"tk2/owners/{invite['id']}/"
        for title, path in record(invite.get("papers")).items():
            safe = text(path).startswith(prefix) and ".." not in text(path)
            rows.append({"id": digest([uid, invite["id"], title, path]), "home": text(invite.get("houseName")) or text(invite.get("ownerName")),
                         "title": text(title), "addedMs": ms(invite.get("papersAt")), "canOpen": safe, "path": path if safe else ""})
    return sorted(rows, key=lambda row: -row["addedMs"])


class OwnerLinks(AdminPortal):
    def __init__(self, store, *, site, live, now=None):
        super().__init__(store, now=now)
        self.site, self.live = site, live

    async def create(self, auth, data):
        admin = await self.admin(auth)
        data = record(data)
        uid = document_id(data.get("uid"))
        name = words(data.get("ownerName"), 2, 80, "Write the owner's name.")
        home = words(data.get("houseName"), 2, 120, "Write which home this is.")
        recipient = recipient_of(data.get("recipient"))
        ask = data.get("ask", "house")
        require(ask in ASKS, "Choose what to ask the owner for.")
        # Pressing twice, or a reminder, gives the same link again.
        same = next((row for row in await self.store.owner_invites(uid, recipient)
                     if text(row.get("houseName")) == home and row.get("ask", "house") == ask), None)
        invite_id = same["id"] if same else "".join(secrets.choice(LETTERS) for _ in range(20))
        link = link_of(self.site, invite_id, name, recipient, ask)
        if same:
            return {"inviteId": invite_id, "link": link, "again": True}

        async def save(tx):
            broker = record(await tx.get("tk2Brokers/" + uid))
            user = record(await tx.get("users/" + uid))
            require(text(broker.get("name")), "This property agent is no longer here.", "not-found")
            require(user.get("paused") is not True, "This property agent's account is paused.", "failed-precondition")
            # Same gate as the app on live: no owner is asked before the broker can be paid.
            ways = listed(record(record(broker.get("account")).get("payout")).get("methods"))
            require(not self.live or ways, "The property agent must add a UPI ID or bank first.", "failed-precondition")
            require(recipient not in (recipient_or_none(broker.get("phone")), text(user.get("email")).lower()),
                    "This is the property agent's own contact. Use the owner's.")
            tx.set("tk2Invites/" + invite_id, {
                "brokerUid": uid, "brokerName": text(broker.get("name")), "brokerPhone": text(broker.get("phone")),
                "houseName": home, "ownerName": name, "recipient": recipient, "createdAt": self.store.timestamp(),
                "ask": ask, "startedBy": "team"})
            self.audit(tx, admin, "broker.ownerLink", "tk2Invites/" + invite_id, uid, name)

        await self.store.transaction(save)
        return {"inviteId": invite_id, "link": link, "again": False}


def recipient_or_none(value):
    digits = re.sub(r"[^0-9]", "", text(value))
    return "+" + ("91" + digits if len(digits) == 10 else digits) if digits else None
