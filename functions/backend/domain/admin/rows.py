"""Turns saved records into the plain rows the admin portal shows.

Read only. Money is integer paise, times are epoch milliseconds, and an
unknown gateway fee stays None: it is never shown as zero.
"""

from backend.domain.admin.live import live_bank, live_payouts, live_visit, needs_review
from backend.domain.admin.values import digest, group, last_ten, listed, ms, record, text, whole  # noqa: F401

EARNED = ("done", "noShow", "customerCancelled")
CANCELLED = ("cancelled", "customerCancelled", "customerCancelledLate")
MOVING = ("posting", "processing", "releasing", "awaiting_settlement")
DEAD = ("cancelled", "reversed")
WAITING_STAGES = ("ready", "paused", "moving", "checking", "failed")
# Slowest news first: one payment with several receivers shows its worst part.
STAGE_ORDER = ("failed", "checking", "paused", "ready", "moving", "sent", "no_payout")

PAPER_TITLES = {
    "ownerAadhaar": "Owner Aadhaar",
    "ownership": "Ownership proof",
    "cheque": "Owner's bank paper",
    "prevAgreement": "Previous tenant agreement",
    "pmAgreement": "Property management agreement",
    "rentAgreement": "Rent agreement",
    "moveIn": "Move-in photos",
    "moveOut": "Move-out photos",
    "tenantAadhaar": "Tenant Aadhaar",
    "tenantPan": "Tenant PAN",
}


def houses_of(uid, profile, saved):
    """Managed houses, from their own records or from a profile saved before those existed."""
    moved, profile = {row["id"] for row in saved}, record(profile)
    old = [] if profile.get("recordSchema") == 1 else [
        {**house, "id": text(house.get("id")) or str(index), "brokerUid": uid} for index, house in enumerate(listed(profile.get("managed")))]
    return [*saved, *(row for row in old if row["id"] not in moved)]


class Snapshot:
    """One read of every collection the portal needs, indexed once."""

    def __init__(self, data, now):
        self.now = now
        self.truncated = data.get("truncated", [])
        rows = {name: data.get(name, []) for name in (
            "brokers", "listings", "visits", "payments", "invites", "tenantLinks", "deals",
            "invoices", "transfers", "queue", "contracts", "controls", "notes", "users", "logins", "tenants",
            "managed", "private", "liveTransfers", "liveQueue", "beneficiaries", "onboarding")}
        self.mode = data.get("mode", "test")
        self.visits, self.payments = rows["visits"], rows["payments"]
        self.invites, self.tenant_links, self.deals = rows["invites"], rows["tenantLinks"], rows["deals"]
        self.invoice_rows, self.transfers = rows["invoices"], rows["transfers"]
        self.profiles = {row["id"]: row for row in rows["brokers"]}
        self.controls = {row["id"]: row for row in rows["controls"]}
        self.notes = {row["id"]: row for row in rows["notes"]}
        self.listings = {row["id"]: row for row in rows["listings"]}
        self.contracts = {row["id"]: row for row in rows["contracts"]}
        self.invoices = {row["id"]: row for row in rows["invoices"]}
        self.queue = {row["id"]: row for row in rows["queue"]}
        self.payment_of = {row["id"]: row for row in rows["payments"]}
        self.lines = group(rows["transfers"], "invoiceId")
        self.listings_of = group(rows["listings"], "brokerUid")
        def indexed(name):
            return {row["id"]: row for row in rows[name]}

        self.users, self.logins, self.private = indexed("users"), indexed("logins"), indexed("private")
        self.logins_known = "logins" in data
        self.live_transfers, self.live_queue = indexed("liveTransfers"), indexed("liveQueue")
        self.beneficiaries, self.onboarding = indexed("beneficiaries"), indexed("onboarding")
        # Record ids are only unique inside one broker's phone.
        self.tenants = [{**row, "key": f"{row['brokerUid']}/{row['id']}"} for row in rows["tenants"]]
        self.managed = [{**row, "key": digest([row["brokerUid"], row["id"]])} for uid, saved in group(rows["managed"], "brokerUid", [*self.profiles]).items()
                        for row in houses_of(uid, self.profiles.get(uid), saved)]
        self.managed_of = group(self.managed, "brokerUid")
        # An owner who first signed up as an agent, by mistake or before the
        # owner link came, keeps that role in the record but never worked as one.
        owners = {row.get("ownerUid") for row in (*self.invites, *self.private.values())} | {row.get("verifiedOwnerUid") for row in self.deals}
        working = {row.get("brokerUid") for row in (*self.listings.values(), *self.private.values(), *self.visits, *self.invites, *self.tenant_links,
                                                    *self.deals, *self.tenants, *self.managed)}
        self.really_owners = {uid for uid in owners - working if text(uid) and self.users.get(uid, {}).get("approvalStatus") != "approved"}
        self.uids = sorted({uid for uid in (
            *self.profiles, *self.listings_of, *(row.get("brokerUid") for row in self.visits),
            *(uid for uid in self.users if "broker" in self.roles(uid)))
            if text(uid) and uid not in self.really_owners and not self.erased(uid)})

    def roles(self, uid):
        roles = self.users.get(uid, {}).get("roles")
        roles = [role for role in roles if isinstance(role, str)] if isinstance(roles, list) else []
        if "broker" in roles and uid in self.really_owners:
            return [*(role for role in roles if role not in ("broker", "owner")), "owner"]
        return roles

    def erased(self, uid):
        """A deleted account leaves an empty, locked record behind."""
        return record(self.users.get(uid, {}).get("accountClosure")).get("permanent") is True

    def paused(self, uid):
        return (self.users.get(uid, {}).get("paused") is True or self.control(uid).get("accountPaused") is True
                or self.logins.get(uid, {}).get("disabled") is True)

    def has_payout(self, uid):
        return bool(payout_methods(self.profiles.get(uid, {})))

    def bank(self, uid):
        if self.mode == "live":
            return live_bank(self, uid)
        return bank_state(self.profiles.get(uid, {}), self.control(uid))

    def complete(self, *names):
        """False when a collection was cut short, so absence proves nothing."""
        return not any(name in self.truncated for name in names)

    def name(self, uid):
        profile = self.profiles.get(uid, {})
        if text(profile.get("name")):
            return text(profile["name"])
        return (text(self.users.get(uid, {}).get("displayName")) or text(self.logins.get(uid, {}).get("name"))
                or next((text(row.get("bn")) for row in self.listings_of.get(uid, []) if text(row.get("bn"))), ""))

    def home(self, listing_id):
        listing = self.listings.get(listing_id)
        return (text(listing.get("t")) or "Home without a name") if listing else "Home removed"

    def control(self, uid):
        return self.controls.get(uid, {})

    def visit_invoice(self, visit_id):
        return self.invoices.get(digest(["visit", visit_id]), {})

    def visit_queue(self, visit_id):
        return self.queue.get("visit_" + digest(visit_id), {})


def payout_methods(profile):
    """The broker's saved ways to get money, main one first."""
    payout = record(record(profile.get("account")).get("payout"))
    methods = listed(payout.get("methods"))
    return sorted(methods, key=lambda row: row.get("id") != payout.get("primary"))


def payout_target(method):
    return (text(method.get("upiId")).lower() if method.get("type") == "upi"
            else f"{text(method.get('accountNumber'))}|{text(method.get('ifsc')).upper()}")


def masked_upi(value):
    name, _, bank = text(value).partition("@")
    return f"{name[:2]}••••@{bank}" if bank else "UPI"


def method_summary(method):
    if method.get("type") == "upi":
        return "UPI · " + masked_upi(method.get("upiId"))
    return f"{text(method.get('bank')) or 'Bank'} · ending {text(method.get('accountNumber'))[-4:]}"


def bank_state(profile, control):
    methods = payout_methods(profile)
    if not methods:
        return {"state": "none", "summary": "", "mark": ""}
    mark = digest([profile.get("id"), payout_target(methods[0])])
    checked = control.get("bankMark")
    state = "unchecked" if not checked else "checked" if checked == mark else "changed"
    return {"state": state, "summary": method_summary(methods[0]), "mark": mark}


def line_stage(snapshot, line):
    state = line.get("state")
    if state in ("reserved", "held"):
        paused = snapshot.control(line.get("recipientUid")).get("moneyPaused") is True
        return "paused" if paused else "ready"
    if state in MOVING:
        return "moving"
    return {"failed": "failed", "settled": "sent", "cancelled": "no_payout", "reversed": "no_payout"}.get(state, "checking")


def payouts(snapshot, invoice):
    return [{
        "lineId": line.get("lineId", line["id"]), "toUid": text(line.get("recipientUid")),
        "toName": snapshot.name(line.get("recipientUid")), "role": line.get("role", "broker"),
        "amountPaise": whole(line.get("amountPaise")), "stage": line_stage(snapshot, line),
    } for line in snapshot.lines.get(invoice.get("id"), [])]


def sent_to_broker(lines):
    return sum(max(0, whole(row.get("amountPaise")) - whole(row.get("reversedPaise")))
               for row in lines if row.get("state") == "settled" and row.get("role") == "broker")


def visit_stage(snapshot, visit, invoice, parts):
    refund = visit.get("refundStatus")
    if (whole(visit.get("refundAmountPaise")) and refund != "not_required"
            and not (refund == "processed" and whole(visit.get("brokerEntitlementPaise")) > 0)):
        return {"processed": "returned", "failed": "return_failed"}.get(refund, "returning")
    if visit.get("status") == "booked":
        return "visit_waiting"
    if visit.get("settlementStatus") == "fee_pending" or live_visit(visit) and needs_review(snapshot, visit):
        return "checking"
    if visit.get("status") not in EARNED or not whole(visit.get("brokerEntitlementPaise")):
        return "no_payout"
    if invoice.get("status") == "refunded":
        return "returned"
    if invoice.get("activeRefundId"):
        return "returning"
    if invoice.get("review"):
        return "checking"
    if parts:
        return min((row["stage"] for row in parts), key=STAGE_ORDER.index)
    return "paused" if snapshot.control(visit.get("brokerUid")).get("moneyPaused") is True else "ready"


def visit_money(snapshot, visit):
    invoice = snapshot.visit_invoice(visit["id"])
    live = live_visit(visit)
    parts = live_payouts(snapshot, visit) if live else payouts(snapshot, invoice)
    sent = sum(row["amountPaise"] for row in parts if row["stage"] == "sent") if live else sent_to_broker(snapshot.lines.get(invoice.get("id"), []))
    stage = visit_stage(snapshot, visit, invoice, parts)
    paid, broker = whole(visit.get("amountPaise")), whole(visit.get("brokerEntitlementPaise"))
    returned = whole(visit.get("refundAmountPaise")) if visit.get("refundStatus") != "not_required" else 0
    extra = max(0, whole(invoice.get("refundedPaise")) - whole(invoice.get("visitRefundPaise")))
    returned += extra
    if extra:
        broker = sum(whole(line.get("amountPaise")) - whole(line.get("reversedPaise")) for line in
                     snapshot.lines.get(invoice["id"], []) if line.get("role") == "broker" and line.get("state") not in DEAD)
    fee = invoice.get("gatewayFeePaise") if type(invoice.get("gatewayFeePaise")) is int else None
    if fee is None and type(visit.get("gatewayFeePaise")) is int:
        fee = visit["gatewayFeePaise"]
    lines = snapshot.lines.get(invoice.get("id"), [])
    if fee is not None:
        for line in lines:
            if line.get("providerId") and type(line.get("providerFeePaise")) is not int:
                fee = None
                break
            fee += whole(line.get("providerFeePaise")) + whole(line.get("previousFeesPaise"))
    finished = visit.get("status") != "booked"
    payment = snapshot.payment_of.get(visit["id"], {})
    return {
        "id": visit["id"], "purpose": "visit", "brokerUid": text(visit.get("brokerUid")),
        "brokerName": snapshot.name(visit.get("brokerUid")), "customerName": text(visit.get("customerName")),
        "home": snapshot.home(visit.get("listingId")), "atMs": ms(payment.get("capturedAtMs")) or ms(visit.get("createdAtMs")),
        "paidPaise": paid, "feePaise": fee, "returnedPaise": returned,
        "keptPaise": paid - returned - broker - fee if finished and fee is not None else None,
        "brokerAbsence": visit.get("brokerAbsence", ""), "refundStatus": visit.get("refundStatus", ""),
        "penaltyAppliedPaise": visit.get("penaltyAppliedPaise", 0),
        "commissionBps": visit.get("commissionBps"),
        "commissionPaise": record(invoice.get("retained")).get("commission", visit.get("commissionPaise")),
        "brokerGetsPaise": broker, "sentPaise": sent, "real": live,
        "customerUid": text(visit.get("customerUid")), "stage": stage, "invoiceId": invoice.get("id", ""), "payouts": parts,
        "paymentId": text(visit.get("gatewayPaymentId")), "orderId": text(payment.get("orderId")),
        "refundId": text(visit.get("refundId")), "visitStatus": text(visit.get("status")),
    }


def invoice_money(snapshot, invoice):
    """Rent, deposit and brokerage payments that did not start as a visit."""
    lines = snapshot.lines.get(invoice["id"], [])
    parts = payouts(snapshot, invoice)
    broker_uid = text(snapshot.contracts.get(invoice.get("contractId"), {}).get("brokerUid"))
    retained, planned = record(invoice.get("retained")), invoice.get("planCreated") is True
    fee = invoice.get("gatewayFeePaise") if type(invoice.get("gatewayFeePaise")) is int else None
    if invoice.get("status") == "refunded":
        stage = "returned"
    elif invoice.get("activeRefundId"):
        stage = "returning"
    elif invoice.get("review"):
        stage = "checking"
    elif parts:
        stage = min((row["stage"] for row in parts), key=STAGE_ORDER.index)
    else:
        stage = "no_payout" if planned else "ready"
    kept = whole(retained.get("commission")) + whole(retained.get("consultancy"))
    return {
        "id": invoice["id"], "purpose": text(invoice.get("purpose")), "brokerUid": broker_uid,
        "brokerName": snapshot.name(broker_uid), "customerName": "", "home": text(invoice.get("title")),
        "atMs": ms(invoice.get("createdAtMs")), "paidPaise": whole(invoice.get("amountPaise")), "feePaise": fee,
        "returnedPaise": whole(invoice.get("refundedPaise")),
        "keptPaise": kept - fee if planned and fee is not None else None,
        "brokerShareBps": invoice.get("brokerShareBps"),
        "commissionBps": invoice.get("commissionBps"),
        "commissionPaise": retained.get("commission") if planned else None,
        "brokerGetsPaise": sum(whole(row.get("amountPaise")) - whole(row.get("reversedPaise")) for row in lines
                               if row.get("role") == "broker" and row.get("state") not in DEAD),
        "sentPaise": sent_to_broker(lines), "stage": stage, "invoiceId": invoice["id"], "payouts": parts,
        "paymentId": text(invoice.get("gatewayPaymentId")), "orderId": text(invoice.get("orderId")),
        "refundId": "", "visitStatus": "",
    }


def money_rows(snapshot):
    rows = [visit_money(snapshot, visit) for visit in snapshot.visits
            if visit.get("paymentVersion") == 1 and visit.get("paymentStatus") == "captured"
            and (snapshot.mode != "live" or live_visit(visit))]
    rows += [invoice_money(snapshot, invoice) for invoice in snapshot.invoice_rows
             if not invoice.get("sourceVisitId") and invoice.get("status") in ("captured", "refunded")]
    return sorted(rows, key=lambda row: -row["atMs"])


def deal_status(deal):
    """b, t and o are the broker's, tenant's and owner's own parts of a deal."""
    if record(deal.get("b")).get("ended"):
        return "off"
    paid = record(record(deal.get("completion")).get("t")).get("paid") is True
    return "moved_in" if paid and record(deal.get("t")).get("keysOk") is True else "open"


def request_rows(snapshot):
    def row(source, type_, who, phone, home, at, created, status):
        uid = text(source.get("brokerUid"))
        return {"id": source["id"], "type": type_, "brokerUid": uid, "brokerName": snapshot.name(uid),
                "who": text(who), "phone": text(phone), "home": home, "atMs": at,
                "createdMs": ms(created), "status": status}

    rows = [row(v, "visit", v.get("customerName"), v.get("customerPhone"), snapshot.home(v.get("listingId")),
                ms(v.get("at")), v.get("createdAtMs") or v.get("createdAt"), text(v.get("status"))) for v in snapshot.visits]
    rows += [row(i, "owner_link", i.get("ownerName"), i.get("recipient"), text(i.get("houseName")), 0, i.get("createdAt"),
                 "home_added" if i.get("listingId") else "opened" if i.get("ownerUid") else "waiting") for i in snapshot.invites]
    rows += [row(t, "tenant_form", t.get("name"), t.get("phone"), "", 0, t.get("createdAt"), text(t.get("status")))
             for t in snapshot.tenant_links]
    rows += [row(d, "deal", d.get("tenantName"), d.get("tenantPhone"), text(d.get("title")), 0, d.get("createdAt"),
                 deal_status(d)) for d in snapshot.deals]
    return sorted(rows, key=lambda item: -item["createdMs"])


def paper_id(uid, house, document):
    return digest([uid, house.get("id"), document.get("id"), document.get("path")])


def papers(uid, houses):
    """Every document in the broker's managed houses, with its private file path."""
    prefix = f"tk2/people/{uid}/managed/"
    rows = []
    for house in houses:
        for document in listed(house.get("docs")):
            path = text(document.get("path")).removeprefix("cloud:")
            safe = text(document.get("path")).startswith("cloud:") and path.startswith(prefix) and ".." not in path
            rows.append({"id": paper_id(uid, house, document), "home": text(house.get("title")) or text(house.get("address")),
                         "title": PAPER_TITLES.get(document.get("kind")) or text(document.get("name")) or "Other paper",
                         "addedMs": ms(document.get("addedAt")), "canOpen": safe, "path": path if safe else ""})
    return sorted(rows, key=lambda row: -row["addedMs"])


def area_of(listing, city):
    """The area from "Society, Area, City"."""
    parts = [part.strip() for part in text(listing.get("a")).split(",") if part.strip()]
    if len(parts) > 1 and parts[-1].lower() == text(city).lower():
        parts.pop()
    return parts[-1] if parts else ""


def broker_rows(snapshot, money, problems):
    money_of, visits_of = group(money, "brokerUid"), group(snapshot.visits, "brokerUid")
    problems_of = group([row for row in problems if not row["sorted"]], "brokerUid")
    invites_of = group(snapshot.invites, "brokerUid")
    rows = []
    for uid in snapshot.uids:
        profile, control = snapshot.profiles.get(uid, {}), snapshot.control(uid)
        account, user = record(profile.get("account")), snapshot.users.get(uid, {})
        homes, visits, own = snapshot.listings_of.get(uid, []), visits_of.get(uid, []), money_of.get(uid, [])
        active = [row for row in homes if row.get("active", True) is True]
        statuses = [row.get("status") for row in visits]
        areas = list(dict.fromkeys(area for row in active if (area := area_of(row, account.get("city")))))
        waiting = [row for row in own if row["stage"] in WAITING_STAGES]
        rows.append({
            "uid": uid, "name": snapshot.name(uid),
            "phone": text(profile.get("phone")) or text(user.get("phone")) or next((text(row.get("bp")) for row in homes if row.get("bp")), ""),
            "email": text(account.get("email")) or text(user.get("email")), "city": text(account.get("city")), "areas": areas[:4],
            "rera": text(account.get("reraNumber")), "kind": text(control.get("kind")), "note": text(control.get("note")),
            "moneyPaused": control.get("moneyPaused") is True, "moneyPausedReason": text(control.get("moneyPausedReason")),
            "bookingsStopped": control.get("bookingsStopped") is True,
            "bookingsStoppedReason": text(control.get("bookingsStoppedReason")), "missing": uid not in snapshot.profiles and not user,
            "paused": snapshot.paused(uid),
            "bank": snapshot.bank(uid), "homes": len(homes), "activeHomes": len(active),
            "visits": len(visits), "visitsDone": statuses.count("done"), "visitsNoShow": statuses.count("noShow"),
            "visitsUpcoming": sum(row.get("status") == "booked" and ms(row.get("at")) >= snapshot.now for row in visits),
            "visitsCancelled": sum(status in CANCELLED for status in statuses),
            "earnedPaise": sum(row["brokerGetsPaise"] for row in own if row["stage"] not in ("returning", "returned")),
            "sentPaise": sum(row["sentPaise"] for row in own),
            "waitingPaise": sum(max(0, row["brokerGetsPaise"] - row["sentPaise"]) for row in waiting),
            "papers": len(papers(uid, snapshot.managed_of.get(uid, []))), "problems": len(problems_of.get(uid, [])),
            "urgent": sum(row["level"] == "urgent" for row in problems_of.get(uid, [])),
            "lastActiveMs": max([ms(profile.get("updatedAt")), *(ms(row.get("updatedAt")) for row in homes),
                                 *(ms(row.get("doneAt")) for row in visits),
                                 *(ms(row.get("createdAt")) for row in invites_of.get(uid, []))]),
        })
    return sorted(rows, key=lambda row: (-row["urgent"], -row["waitingPaise"], row["name"].lower(), row["uid"]))


def totals(money):
    known = [row["feePaise"] for row in money if row["feePaise"] is not None]
    settled = [row["keptPaise"] for row in money if row["keptPaise"] is not None]
    return {
        "paidPaise": sum(row["paidPaise"] for row in money), "feePaise": sum(known), "feeUnknown": len(money) - len(known),
        "brokersGetPaise": sum(row["brokerGetsPaise"] for row in money), "sentPaise": sum(row["sentPaise"] for row in money),
        "waitingPaise": sum(max(0, row["brokerGetsPaise"] - row["sentPaise"]) for row in money if row["stage"] in WAITING_STAGES),
        "returnedPaise": sum(row["returnedPaise"] for row in money), "keptPaise": sum(settled),
    }


def home_rows(snapshot, uid):
    rows = [{"id": row["id"], "title": text(row.get("t")) or "Home without a name", "area": text(row.get("a")),
             "rentRupees": whole(row.get("rent")), "feeRupees": whole(row.get("fee")), "active": row.get("active", True) is True,
             "photo": next((link for link in (row.get("ph") or []) if text(link).startswith("https://")), ""),
             "ownerAdded": bool(row.get("inviteId")), "updatedMs": ms(row.get("updatedAt"))}
            for row in snapshot.listings_of.get(uid, [])]
    return sorted(rows, key=lambda row: (not row["active"], -row["updatedMs"]))


def bank_rows(profile):
    return [{"kind": "upi" if row.get("type") == "upi" else "bank",
             "title": "UPI" if row.get("type") == "upi" else text(row.get("bank")) or "Bank account",
             "line": masked_upi(row.get("upiId")) if row.get("type") == "upi" else f"•••• {text(row.get('accountNumber'))[-4:]}",
             "holder": text(row.get("holder")) or text(row.get("name")), "main": index == 0}
            for index, row in enumerate(payout_methods(profile))]


ADMIN_ACTIONS = {
    "broker.approvedAfterOnboarding": "Approved after onboarding",
    "broker.commission": "Commission changed",
    "broker.kind": "Badge changed", "broker.note": "Private note changed", "broker.moneyPaused": "Money paused",
    "broker.moneyResumed": "Money started again", "broker.bookingsStopped": "New bookings stopped",
    "broker.bookingsResumed": "New bookings started again", "broker.bankChecked": "Bank marked as checked",
    "broker.fileOpened": "Paper opened", "account.edited": "Details changed", "account.approved": "Account approved",
    "account.rejected": "Account rejected", "account.paused": "Account paused", "account.resumed": "Account started again",
    "account.deleteStarted": "Account deletion started", "account.deleted": "Account deleted",
    "tenant.edited": "Tenant details changed", "tenant.removed": "Tenant removed",
    "broker.approved": "Account approved", "broker.rejected": "Account rejected", "user.paused": "Account paused",
    "user.resumed": "Account started again", "broker.problemNote": "Problem note added", "broker.problemSorted": "Problem marked as sorted",
}


def history_rows(snapshot, uid, money, documents, audits):
    rows = []

    def add(at, words, by, name=""):
        if ms(at):
            rows.append({"atMs": ms(at), "text": words, "by": by, "byName": text(name)})

    broker = snapshot.name(uid)
    for home in snapshot.listings_of.get(uid, []):
        add(home.get("updatedAt"), f"Home updated: {snapshot.home(home['id'])}", "broker", broker)
    for visit in snapshot.visits:
        if visit.get("brokerUid") != uid:
            continue
        home, who = snapshot.home(visit.get("listingId")), visit.get("customerName")
        add(visit.get("createdAtMs") or visit.get("createdAt"), f"Visit booked: {home}", "customer", who)
        add(visit.get("doneAt"), f"Visit done: {home}", "broker", broker)
        status = visit.get("status")
        if status in (*CANCELLED, "noShow"):
            words = {"cancelled": "Agent cancelled the visit", "noShow": "Customer did not come"}.get(status, "Customer cancelled the visit")
            by_customer = status.startswith("customer")
            add(visit.get("changedAtMs"), f"{words}: {home}", "customer" if by_customer else "broker", who if by_customer else broker)
    for invite in snapshot.invites:
        if invite.get("brokerUid") == uid:
            add(invite.get("createdAt"), f"Link sent to owner {text(invite.get('ownerName'))}".strip(), "broker", broker)
            if invite.get("listingId"):
                add(invite.get("updatedAt"), "Owner added the home", "owner", invite.get("ownerName"))
    for link in snapshot.tenant_links:
        if link.get("brokerUid") == uid:
            add(link.get("createdAt"), f"Form sent to {text(link.get('name')) or 'a tenant'}", "broker", broker)
            add(link.get("filledAt"), "Tenant filled the form", "customer", link.get("name"))
    for deal in snapshot.deals:
        if deal.get("brokerUid") == uid:
            add(deal.get("createdAt"), f"Deal started: {text(deal.get('title'))}", "broker", broker)
    for document in documents:
        add(document["addedMs"], f"Paper added: {document['title']}", "broker", broker)
    for audit in audits:
        words = ADMIN_ACTIONS.get(audit.get("action"), "Changed by the office")
        detail = text(record(audit.get("metadata")).get("text"))
        add(audit.get("atMs"), f"{words}: {detail}" if detail else words, "admin", audit.get("adminName"))
    return sorted(rows, key=lambda row: -row["atMs"])[:300]
