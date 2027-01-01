"""Joins every record about one tenant or owner into one person with a journey.

The same person can be a contact in two brokers' apps, a visitor on the web and
a tenant in a managed house. The phone number ties them together. Brokers keep
their login id; they are not built here.
"""

from backend.domain.admin.deals import STAGES, deal_row, handover_at, last_change, owner_due, parts, stage
from backend.domain.admin.rent import day_ms, has_tenant, house_title, iso_day
from backend.domain.admin.rows import digest, last_ten, listed, ms, record, text, whole

LEFT = {"off": "Not looking any more", "found": "Found a home"}
WHY_LEFT = {"found-with-us": "Found a home with us", "found-elsewhere": "Found a home somewhere else",
            "stopped": "Stopped looking", "tenant-gone": "Does not answer"}
BUCKETS = ("tenants", "links", "visits", "deals", "houses", "past", "invites", "homes")


class Book:
    def __init__(self, snapshot):
        self.data, self.people, self.phones, self.ids = snapshot, {}, {}, {}
        self._learn_phones()
        self._fill()

    def _learn_phones(self):
        data = self.data
        pairs = [(row["id"], row.get("phone")) for row in data.users.values()]
        pairs += [(row["id"], row.get("phone")) for row in data.logins.values()]
        pairs += [(row.get("customerUid"), row.get("customerPhone")) for row in data.visits]
        for deal in data.deals:
            pairs += [(deal.get("tenantUid"), deal.get("tenantPhone")), (deal.get("verifiedOwnerUid"), deal.get("ownerPhone"))]
        for uid, phone in pairs:
            if text(uid) and last_ten(phone):
                self.phones.setdefault(uid, last_ten(phone))

    def key(self, uid, contact, fallback):
        contact = text(contact)
        return (last_ten(contact) or self.phones.get(uid) or (contact.lower() if "@" in contact else "")
                or ("uid:" + uid if text(uid) else "row:" + fallback))

    def find(self, role, uid, contact, fallback):
        return self.ids.get((role, self.key(uid, contact, fallback)), "")

    def person(self, role, uid, contact, fallback, *, name="", broker="", at=0):
        key = self.key(uid, contact, fallback)
        if (role, key) not in self.ids:
            id = digest([role, key])
            self.ids[(role, key)] = id
            self.people[id] = {"id": id, "role": role, "names": [], "phone": "", "email": "", "uids": [], "brokers": [],
                               "times": [], **{bucket: [] for bucket in BUCKETS}}
        row = self.people[self.ids[(role, key)]]
        contact = text(contact)
        if "@" in contact:
            row["email"] = row["email"] or contact
        elif contact:
            row["phone"] = row["phone"] or contact
        for field, value in (("names", text(name)), ("uids", text(uid)), ("brokers", text(broker))):
            if value and value not in row[field]:
                row[field].append(value)
        if ms(at):
            row["times"].append(ms(at))
        return row

    def _fill(self):
        data = self.data
        for row in data.tenants:
            person = self.person("tenant", "", row.get("phone"), row["key"], name=row.get("name"), broker=row["brokerUid"], at=row.get("createdAt"))
            person["tenants"].append(row)
            person["email"] = person["email"] or text(row.get("email"))
        for row in data.tenant_links:
            self.person("tenant", "", row.get("phone"), row["id"], name=row.get("name"), broker=row.get("brokerUid"),
                        at=row.get("createdAt"))["links"].append(row)
        for row in data.visits:
            self.person("tenant", row.get("customerUid"), row.get("customerPhone"), row["id"], name=row.get("customerName"),
                        broker=row.get("brokerUid"), at=row.get("createdAtMs") or row.get("createdAt"))["visits"].append(row)
        for row in data.deals:
            self.person("tenant", row.get("tenantUid"), row.get("tenantPhone"), row["id"], name=row.get("tenantName"),
                        broker=row.get("brokerUid"), at=row.get("createdAt"))["deals"].append(row)
            self.person("owner", row.get("verifiedOwnerUid"), row.get("ownerPhone"), row["id"], name=row.get("ownerName"),
                        broker=row.get("brokerUid"), at=row.get("createdAt"))["deals"].append(row)
        for row in data.managed:
            broker, at = row["brokerUid"], row.get("createdAt")
            if has_tenant(row):
                self.person("tenant", "", row.get("tenantPhone"), row["key"], name=row.get("tenantName"), broker=broker,
                            at=at)["houses"].append(row)
            if text(row.get("ownerName")) or text(row.get("ownerPhone")):
                owner = self.person("owner", "", row.get("ownerPhone"), row["key"], name=row.get("ownerName"), broker=broker, at=at)
                owner["houses"].append(row)
                owner["email"] = owner["email"] or text(row.get("ownerEmail"))
            for index, old in enumerate(listed(row.get("pastTenants"))):
                self.person("tenant", "", old.get("phone"), f"{row['key']}/{old.get('id') or index}", name=old.get("name"),
                            broker=broker)["past"].append({**old, "house": row})
        for row in data.invites:
            self.person("owner", row.get("ownerUid"), row.get("recipient"), row["id"], name=row.get("ownerName"),
                        broker=row.get("brokerUid"), at=row.get("createdAt"))["invites"].append(row)
        for row in data.private.values():
            answers, listing = record(row.get("ownerAnswers")), record(row.get("listing"))
            name = text(answers.get("ownerName")) or text(listing.get("ownerName"))
            contact = text(listing.get("ownerPhone")) or text(answers.get("ownerContact")) or text(row.get("ownerContact"))
            if name or contact or text(row.get("ownerUid")):
                self.person("owner", row.get("ownerUid"), contact, row["id"], name=name, broker=row.get("brokerUid"),
                            at=listing.get("createdAt"))["homes"].append(row)
        for row in data.users.values():
            for role in ("tenant", "owner"):
                if role in data.roles(row["id"]) and not data.erased(row["id"]):
                    person = self.person(role, row["id"], row.get("phone"), row["id"], name=row.get("displayName"), at=row.get("createdAt"))
                    person["email"] = person["email"] or text(row.get("email"))


# ------------------------------------------------------------------- journey

def journey(steps, *, finished=False, strict=False, start=0):
    """Steps are (title, done, at, words). A later finished step means an
    earlier empty one was simply never written down, unless `strict`. Nothing waits before `start`."""
    reached = max((index for index, step in enumerate(steps) if step[1]), default=start - 1)
    reached = max(reached, start)
    rows, waiting = [], not finished
    for index, (title, done, at, words) in enumerate(steps):
        state = "done" if done else "skip" if index < reached and not strict else "now" if waiting else "later"
        waiting = waiting and state != "now"
        rows.append({"title": title, "state": state, "atMs": ms(at) if done else 0, "text": words})
    return rows


def newest(rows, at="createdAt"):
    return max(rows, key=lambda row: ms(row.get(at)), default=None)


def first(rows, field, other=""):
    return min((value for row in rows if (value := ms(row.get(field)) or ms(row.get(other)))), default=0)


def open_deal(person):
    going = [row for row in person["deals"] if not text(parts(row)[0].get("ended"))]
    return newest(going or person["deals"])


def living_at(snapshot, house):
    start, end = iso_day(house.get("agreementStart")), iso_day(house.get("agreementEnd"))
    return day_ms(start), day_ms(end)


def tenant_journey(snapshot, person):
    done = [row for row in person["visits"] if row.get("status") == "done"]
    filled = [row for row in person["links"] if row.get("status") in ("filled", "taken")]
    deal = open_deal(person) or {}
    broker, tenant, owner = parts(deal)
    house = newest(person["houses"])
    living = bool(house) or bool(deal) and not broker.get("ended") and stage(deal, snapshot.now)[0] >= 7
    steps = [
        ("Added by a broker", bool(person["tenants"] or person["links"]), first([*person["tenants"], *person["links"]], "createdAt"), ""),
        ("Filled own details", bool(filled), first(filled, "filledAt"), ""),
        ("Booked a visit", bool(person["visits"]), first(person["visits"], "createdAtMs", "createdAt"), counted(person["visits"], "visit")),
        ("Visited a home", bool(done), first(done, "doneAt"), counted(done, "visit")),
        ("Blocked a home", tenant.get("tokenPaid") is True, tenant.get("tokenAt"), money(deal.get("token"))),
        ("Papers checked", record(broker.get("docsOk")).get("tenant") is True, tenant.get("docsAt"), ""),
        ("Agreement signed", bool(text(tenant.get("signed"))), tenant.get("signedAt"), ""),
        ("Move-in money paid", tenant.get("paid") is True, tenant.get("paidAt"), ""),
        ("Got the keys", tenant.get("keysOk") is True, tenant.get("keysAt"), ""),
        ("Living there", living, living_at(snapshot, house)[0] if house else 0, house_title(house) if house else text(deal.get("title")) if living else ""),
    ]
    contact = newest(person["tenants"], "updatedAt") or {}
    gone = contact.get("status") in LEFT and not living
    moved_out = bool(person["past"]) and not living and not deal
    if living:
        group, now = "living", "Living there"
    elif moved_out:
        group, now = "left", "Moved out"
    elif gone:
        group, now = "left", WHY_LEFT.get(contact.get("closeReason"), LEFT[contact["status"]])
    elif broker.get("ended"):
        group, now = "looking", f"Move-in stopped by the {broker['ended']}"
    elif deal:
        group, now = "moving", STAGES[stage(deal, snapshot.now)[0]]
    else:
        group, now = "looking", ""
    # Without a form link nobody waits for it, and a move-in does not wait for a visit.
    start = 4 if group == "moving" else 0 if person["links"] else 2
    return journey(steps, finished=group in ("living", "left"), start=start), group, now


def owner_journey(snapshot, person):
    homes = [*person["homes"]]
    listings = [snapshot.listings.get(row["id"], {}) for row in homes]
    live = [row for row in listings if row and row.get("active", True) is True]
    opened = [row for row in person["invites"] if text(row.get("ownerUid"))]
    deal = open_deal(person) or {}
    broker, tenant, owner = parts(deal)
    house = newest(person["houses"])
    rented = bool(house and has_tenant(house)) or bool(deal) and not broker.get("ended") and stage(deal, snapshot.now)[0] >= 7
    steps = [
        ("Link sent", bool(person["invites"]), first(person["invites"], "createdAt"), ""),
        ("Opened the link", bool(opened), 0, ""),
        ("Home added", bool(homes or person["houses"]), first([record(row.get("listing")) for row in homes] + person["houses"], "createdAt"),
         counted([*homes, *person["houses"]] if not homes else homes, "home")),
        ("Home shown to tenants", bool(live), 0, ""),
        ("Tenant found", bool(deal), deal.get("createdAt"), text(deal.get("tenantName"))),
        ("Papers checked", record(broker.get("docsOk")).get("owner") is True, owner.get("docsAt"), ""),
        ("Agreement signed", bool(text(owner.get("signed"))), owner.get("signedAt"), ""),
        ("Fees paid", bool(deal) and owner_due(deal) == 0, owner.get("paidAt") or owner.get("feeAt"), ""),
        ("Keys given", bool(handover_at(deal)), handover_at(deal), ""),
        ("Home rented", rented, living_at(snapshot, house)[0] if rented and house else 0, ""),
    ]
    if rented:
        group, now = "renting", "Home rented"
    elif deal and not broker.get("ended"):
        group, now = "moving", STAGES[stage(deal, snapshot.now)[0]]
    elif homes or person["houses"]:
        group, now = "finding", "Looking for a tenant" if live or person["houses"] else "Home is hidden"
    else:
        group, now = "invited", ""
    return journey(steps, finished=group == "renting", start=5 if group == "moving" else 0), group, now


def counted(rows, word):
    return f"{len(rows)} {word}{'' if len(rows) == 1 else 's'}" if rows else ""


def money(rupees):
    return f"₹{whole(rupees):,}" if whole(rupees) else ""


def person_row(snapshot, person, rent_of):
    steps, group, now = (tenant_journey if person["role"] == "tenant" else owner_journey)(snapshot, person)
    current = next((row for row in steps if row["state"] == "now"), None)
    reached = [row for row in steps if row["state"] == "done"]
    rents = rent_of.get(person["id"], [])
    deal = open_deal(person) or {}
    house = newest(person["houses"]) or {}
    home = (house_title(house) if house else text(deal.get("title"))
            or next((text(record(row.get("listing")).get("society")) or snapshot.home(row["id"]) for row in person["homes"]), ""))
    uid = next(iter(person["uids"]), "")
    return {
        "id": person["id"], "role": person["role"], "uid": uid, "name": next(iter(person["names"]), ""),
        "phone": person["phone"], "email": person["email"], "group": group,
        "step": now or (f"{reached[-1]['title']}" if reached else "New"), "next": current["title"] if current else "",
        "stepsDone": max((index + 1 for index, row in enumerate(steps) if row["state"] == "done"), default=0), "stepsTotal": len(steps),
        "brokerUids": person["brokers"], "brokerName": ", ".join(snapshot.name(uid) or "No name yet" for uid in person["brokers"][:3]),
        "home": home, "homes": len(person["homes"]) or len(person["houses"]),
        "rentRupees": sum(row["rentRupees"] for row in rents), "lateMonths": sum(row["lateMonths"] for row in rents),
        "missingRupees": sum(row["missingRupees"] for row in rents),
        "rentState": worst(row["months"][0]["state"] for row in rents), "visits": len(person["visits"]),
        "paused": any(snapshot.paused(uid) for uid in person["uids"]),
        "createdMs": min(person["times"], default=0), "lastMs": last_seen(person), "journey": steps,
    }


def worst(states):
    order = ("late", "part", "due", "paid")
    return min(states, key=order.index, default="")


def last_seen(person):
    return max([0, *person["times"], *(ms(row.get("updatedAt")) for row in person["tenants"]),
                *(ms(row.get("filledAt")) for row in person["links"]),
                *(max(ms(row.get("doneAt")), ms(row.get("changedAtMs"))) for row in person["visits"]),
                *(last_change(row) for row in person["deals"])])


def people_rows(snapshot, book, rents):
    rent_of = {}
    for row in rents:
        for id in {row["tenantId"], row["ownerId"]} - {""}:
            rent_of.setdefault(id, []).append(row)
    rows = [person_row(snapshot, person, rent_of) for person in book.people.values()]
    return sorted(rows, key=lambda row: (-row["lateMonths"], -row["lastMs"], row["id"]))


# ------------------------------------------------------------------- one page

def person_page(snapshot, book, row, rents):
    person = book.people[row["id"]]
    role = person["role"]
    return {
        "person": row, "rents": [item for item in rents if item[role + "Id"] == row["id"]],
        "deals": [deal_row(snapshot, deal) for deal in sorted(person["deals"], key=lambda deal: -ms(deal.get("createdAt")))],
        "wants": wants(newest(person["tenants"], "updatedAt")) if role == "tenant" else [],
        "homes": person_homes(snapshot, person), "records": [
            {"brokerUid": item["brokerUid"], "recordId": item["id"], "brokerName": snapshot.name(item["brokerUid"]),
             "name": text(item.get("name")), "phone": text(item.get("phone")), "email": text(item.get("email"))}
            for item in person["tenants"]],
        "history": person_history(snapshot, person),
    }


def wants(contact):
    """What the tenant is looking for, in plain lines."""
    contact = contact or {}
    def words(value):
        return ", ".join(text(item) for item in value if text(item)) if isinstance(value, list) else (
            str(value) if type(value) in (int, float) and value else text(value))
    return [f"{label}: {words(contact.get(field))}" for label, field in (
        ("Budget", "budget"), ("Areas", "areas"), ("Rooms", "rooms"), ("Move in", "moveIn"), ("People", "people"), ("Work", "work"))
        if words(contact.get(field))]


def person_homes(snapshot, person):
    rows = []
    for item in person["homes"]:
        listing = snapshot.listings.get(item["id"], {})
        rows.append({"id": item["id"], "title": snapshot.home(item["id"]), "area": text(listing.get("a")),
                     "rentRupees": whole(listing.get("rent")), "feeRupees": whole(listing.get("fee")),
                     "active": bool(listing) and listing.get("active", True) is True, "ownerAdded": bool(text(item.get("inviteId"))),
                     "updatedMs": ms(listing.get("updatedAt"))})
    return rows


def person_history(snapshot, person):
    rows = []

    def add(at, words, by="", name=""):
        if ms(at):
            rows.append({"atMs": ms(at), "text": words, "by": by, "byName": text(name)})

    tenant = person["role"] == "tenant"
    who = next(iter(person["names"]), "")
    for item in person["tenants"]:
        broker = snapshot.name(item["brokerUid"])
        add(item.get("createdAt"), "Added as a tenant", "broker", broker)
        add(item.get("linkSentAt"), "Details form sent", "broker", broker)
        for note in listed(item.get("notes")):
            add(note.get("at"), f"Note: {text(note.get('text'))}", "broker", broker)
    for item in person["links"]:
        add(item.get("filledAt"), "Filled own details", "customer", who)
    for item in person["invites"]:
        add(item.get("createdAt"), f"Link sent: {text(item.get('houseName')) or 'new home'}", "broker", snapshot.name(item.get("brokerUid")))
        if text(item.get("listingId")):
            add(item.get("updatedAt"), "Added the home", "owner", who)
    for item in person["visits"]:
        home = snapshot.home(item.get("listingId"))
        add(item.get("createdAtMs") or item.get("createdAt"), f"Visit booked: {home}", "customer", who)
        add(item.get("doneAt"), f"Visit done: {home}", "broker", snapshot.name(item.get("brokerUid")))
        if item.get("status") not in ("booked", "done"):
            words = {"cancelled": "Broker cancelled the visit", "noShow": "Did not come for the visit"}.get(item.get("status"), "Cancelled the visit")
            add(item.get("changedAtMs"), f"{words}: {home}")
    for item in person["deals"]:
        broker, their_tenant, their_owner = parts(item)
        own, title = (their_tenant if tenant else their_owner), text(item.get("title"))
        add(item.get("createdAt"), f"Move-in started: {title}", "broker", snapshot.name(item.get("brokerUid")))
        for field, words in (("tokenAt", "Paid to block the home"), ("docsAt", "Sent papers"), ("signedAt", "Signed the agreement"),
                             ("feeAt", "Paid the agreement fee"), ("paidAt", "Paid move-in money" if tenant else "Paid the fees"),
                             ("keysAt", "Got the keys")):
            add(own.get(field), f"{words}: {title}", "customer" if tenant else "owner", who)
        if not tenant:
            add(handover_at(item), f"Keys given: {title}", "broker", snapshot.name(item.get("brokerUid")))
    for house in person["houses"]:
        for row in house_history(snapshot, house):
            rows.append(row)
    for old in person["past"]:
        start, end, title = iso_day(old.get("from")), iso_day(old.get("to")), house_title(old["house"])
        add(day_ms(start), f"Moved in: {title}")
        add(day_ms(end), f"Moved out: {title}")
    return sorted(rows, key=lambda row: -row["atMs"])[:300]


def house_history(snapshot, house):
    broker, title, rows = snapshot.name(house["brokerUid"]), house_title(house), []

    def add(at, words):
        if ms(at):
            rows.append({"atMs": ms(at), "text": f"{words}: {title}", "by": "broker", "byName": broker})

    add(house.get("createdAt"), "Started managing")
    for entry in listed(house.get("paid")):
        kind = {"rent": "Rent received", "fee": "Management fee received", "payout": "Rent sent to owner"}.get(entry.get("kind"), "Money marked")
        add(entry.get("at"), f"{kind} for {text(entry.get('month'))}, {money(entry.get('amount')) or 'amount not written'}")
    for repair in listed(house.get("repairs")):
        name = text(repair.get("title")) or "Repair"
        log = listed(repair.get("log"))
        if not log:
            add(repair.get("createdAt"), f"{name} reported")
        for entry in log:
            add(entry.get("at"), f"{name}: {text(entry.get('text'))}")
    for entry in listed(house.get("work")):
        label = {"checkup": "Inspection done", "owner": "Owner update", "document": "Paper", "tds": "TDS certificate received", "keys": "Keys",
                 "renewal": "Agreement renewed", "moveout": "Move-out", "start": "Management started"}.get(entry.get("kind"), "Note")
        add(entry.get("at"), f"{label}. {text(entry.get('text'))}".strip())
    return rows
