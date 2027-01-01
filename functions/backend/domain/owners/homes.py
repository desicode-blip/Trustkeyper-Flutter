"""What a house owner may see about their own homes.

An owner is matched by the login that opened the agent's link, or by the
verified phone or email the agent saved for them. Nothing the page sends is
trusted. Only named fields leave here: an agent's notes and fees, and the
tenant's number, never do.

Rent is what the agent marked in the app. It is not a bank record.
"""

import time

from backend.domain.accounts.verified_phone import verifiedPhone
from backend.domain.admin.deals import handover_at, parts
from backend.domain.admin.rent import day_ms, has_tenant, iso_day, late_day, month_rows, rupees
from backend.domain.admin.rows import last_ten, listed, ms, record, text, whole
from backend.shared.compat import DomainError

MOST_HOMES = 40
RENTED = "Rented out"
KEY_WORDS = {"Me": "You have the keys", "Security": "Security has the keys"}


class OwnerHomesError(DomainError):
    pass


def require(condition, message, code):
    if not condition:
        raise OwnerHomesError(code, message)


def mine(row, uid, contacts):
    """An agent's row belongs to this owner. A claimed row belongs to its claimer only."""
    claimed = text(row.get("ownerUid"))
    return claimed == uid if claimed else text(row.get("ownerContact")).lower() in contacts


def house_is_mine(house, homes, phone, email):
    if text(house.get("listingId")) in homes:
        return True
    return bool(phone) and last_ten(house.get("ownerPhone")) == last_ten(phone) or bool(email) and text(house.get("ownerEmail")).lower() == email


def houses_of(profile, rows):
    """Managed houses, also from a profile saved the old way."""
    saved = {row["id"]: record(row.get("data")) for row in rows if row.get("deleted") is not True}
    gone = {row["id"] for row in rows if row.get("deleted") is True}
    profile = record(profile)
    # Once records are saved one by one, the old copy in the profile is stale.
    old = {} if profile.get("recordSchema") == 1 else {
        text(row.get("id")): row for row in listed(profile.get("managed")) if text(row.get("id"))}
    return [{**row, "id": id} for id, row in {**old, **saved}.items() if id not in gone]


def moved_in(deal):
    broker, tenant, _ = parts(deal)
    return bool(handover_at(deal)) and tenant.get("keysOk") is True and not text(broker.get("ended"))


def standing(house, deals, inactive):
    """(state, tenant name, living since ms, agreement ends ms)"""
    if house and has_tenant(house):
        return ("occupied", text(house.get("tenantName")), day_ms(iso_day(house.get("agreementStart"))), day_ms(iso_day(house.get("agreementEnd"))))
    going = sorted((row for row in deals if not text(parts(row)[0].get("ended"))), key=lambda row: -ms(row.get("createdAt")))
    for deal in going:
        # Once the agent manages the house, an old move-in says nothing about today.
        if not moved_in(deal):
            return "moving", text(deal.get("tenantName")), 0, 0
        if not house:
            return "occupied", text(deal.get("tenantName")), handover_at(deal), 0
    if not house and text(inactive.get("reason")).startswith(RENTED):
        return "occupied", "", ms(inactive.get("rentStart")) or ms(inactive.get("since")), 0
    return "vacant", "", 0, 0


def months_of(house, profile, now):
    """Each month from the owner's side: what reached them, and what the agent still holds."""
    collects = house.get("collectsRent") is True
    rows = []
    for row in month_rows(house, profile, now):
        received = row["ownerRupees"] if collects else row["amountRupees"]
        state = row["state"]
        if collects:
            state = "paid" if received else "withAgent" if row["amountRupees"] or state == "paid" else state
        rows.append({"month": row["month"], "state": state, "receivedRupees": received,
                     "paidByTenantRupees": row["amountRupees"], "atMs": row["ownerPaidMs"] if collects else row["atMs"]})
    return rows


def address_of(listing, prop):
    seen = []
    for part in (listing.get("door"), listing.get("society"), *text(prop.get("address")).split(",")):
        part = text(part)
        if part and part.lower() not in [value.lower() for value in seen]:
            seen.append(part)
    return ", ".join(seen)


def keys_of(listing, answers):
    who = text(answers.get("keys"))
    lines = [KEY_WORDS.get(who) or text(listing.get("keys")), " · ".join(filter(None, (text(answers.get("keyName")), text(answers.get("keyPhone"))))),
             text(answers.get("keyNote"))]
    return [line for line in lines if line]


def home_row(id, agent, *, private=None, listing=None, house=None, deals=(), invite=None, now=0):
    """One home. Only fields named here are sent."""
    private, public, house, invite = record(private), record(listing), record(house), record(invite)
    saved, answers = record(private.get("listing")), record(private.get("ownerAnswers"))
    prop = record(saved.get("property"))
    profile = record(agent)
    state, tenant, since, ends = standing(house, deals, record(private.get("inactive")))
    rooms, place = text(prop.get("rooms")), text(saved.get("society")) or text(saved.get("locality"))
    title = " · ".join(part for part in (rooms, place) if part) or text(house.get("title")) or text(house.get("address")) or "Your home"
    months = months_of(house, profile, now) if state == "occupied" and house else []
    return {
        "id": id, "title": title, "area": ", ".join(part for part in (text(saved.get("locality")), text(prop.get("city"))) if part),
        "address": address_of(saved, prop) or text(house.get("address")),
        "photos": [value for value in saved.get("photos") or [] if isinstance(value, str) and value.startswith("https://")][:10],
        "state": state, "shown": state == "vacant" and bool(public) and public.get("active", True) is True,
        "tenantName": tenant, "sinceMs": since, "endsMs": ends,
        "rentRupees": rupees(house.get("rent")) or rupees(saved.get("rent")), "depositRupees": rupees(saved.get("deposit")),
        "maintenanceRupees": rupees(saved.get("maintenance")), "maintenanceIncluded": saved.get("maintenanceIncluded") is not False,
        "negotiable": saved.get("rentNegotiable") is True, "managed": bool(house), "agentCollects": house.get("collectsRent") is True,
        "rentDay": whole(house.get("rentDay")) or 1, "lateDay": late_day(profile), "months": months,
        "details": {"rooms": rooms, "sizeSqFt": rupees(prop.get("sizeSqFt")), "furnishing": text(prop.get("furnishing")),
                    "floor": rupees(prop.get("floor")), "totalFloors": rupees(prop.get("totalFloors")), "facing": text(prop.get("facing")),
                    "carParking": rupees(prop.get("carParking")), "bikeParking": rupees(prop.get("bikeParking")),
                    "tenants": text(saved.get("tenants")), "pets": saved.get("pets") if isinstance(saved.get("pets"), bool) else None,
                    "availableFrom": text(saved.get("availableFrom")), "visitDays": text(saved.get("visitDays")),
                    "visitFrom": rupees(saved.get("visitFrom")), "visitTo": rupees(saved.get("visitTo"))} if saved else {},
        "keys": keys_of(saved, answers), "papers": sorted(text(name) for name in record(invite.get("papers")) if text(name)),
        "agentName": text(profile.get("name")) or text(invite.get("brokerName")) or text(public.get("bn")),
        "agentPhone": text(profile.get("phone")) or text(invite.get("brokerPhone")) or text(public.get("bp")),
        "addedMs": ms(saved.get("createdAt")) or ms(house.get("createdAt")),
    }


class OwnerHomes:
    def __init__(self, store, *, now=None):
        self.store = store
        self.now = now or (lambda: int(time.time() * 1000))

    async def read(self, auth, _data=None):
        auth = record(auth)
        uid = auth.get("uid")
        require(uid, "Log in again.", "unauthenticated")
        require(record(await self.store.read(f"users/{uid}")).get("paused") is not True, "This account is paused.", "permission-denied")
        token = record(auth.get("token"))
        phone = verifiedPhone(auth) or ""
        email = text(token.get("email")).lower() if token.get("email_verified") is True else ""
        contacts = [value for value in (phone, email) if value]

        invites = [row for row in await self.store.find("tk2Invites", "ownerUid", uid)]
        found = await self.store.find("tk2Private", "ownerUid", uid)
        for contact in contacts:
            found += await self.store.find("tk2Private", "ownerContact", contact)
        private = {row["id"]: row for row in found if mine(row, uid, contacts) and text(row.get("brokerUid"))}
        private = dict(list(private.items())[:MOST_HOMES])
        # An agent never sees their own saved homes here as an owner.
        private = {id: row for id, row in private.items() if row["brokerUid"] != uid}
        invite_of = {text(row.get("listingId")): row for row in invites if text(row.get("listingId"))}

        agents, houses = {}, {}
        for broker in sorted({row["brokerUid"] for row in [*private.values(), *invites] if text(row.get("brokerUid"))} - {uid}):
            agents[broker] = record(await self.store.read(f"tk2Brokers/{broker}"))
            own = {id for id, row in private.items() if row["brokerUid"] == broker}
            rows = houses_of(agents[broker], await self.store.managed(broker))
            houses[broker] = [row for row in rows if house_is_mine(row, own, phone, email)]

        homes, used = [], set()
        for id, row in private.items():
            broker = row["brokerUid"]
            house = next((item for item in houses[broker] if text(item.get("listingId")) == id), None)
            if house:
                used.add((broker, house["id"]))
            deals = [deal for deal in await self.store.find("tk2Deals", "listingId", id) if deal.get("brokerUid") == broker]
            homes.append(home_row(id, agents[broker], private=row, listing=await self.store.read(f"tk2Listings/{id}"), house=house,
                                  deals=deals, invite=invite_of.get(id), now=self.now()))
        for broker, rows in houses.items():
            homes += [home_row("m-" + row["id"], agents[broker], house=row, now=self.now()) for row in rows if (broker, row["id"]) not in used]
        waiting = [{"houseName": text(row.get("houseName")), "agentName": text(row.get("brokerName")), "agentPhone": text(row.get("brokerPhone"))}
                   for row in invites if not text(row.get("listingId")) and row.get("ask") != "papers"]
        order = ("occupied", "moving", "vacant")
        return {"homes": sorted(homes, key=lambda row: (order.index(row["state"]), -row["addedMs"], row["id"]))[:MOST_HOMES],
                "waiting": waiting, "nowMs": self.now()}
