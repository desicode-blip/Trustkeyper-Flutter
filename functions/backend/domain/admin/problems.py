"""Everything that looks wrong, worked out fresh from the records each time.

A money problem disappears only when the records agree again, so it can carry a
note but cannot be ticked away. A `mark` fingerprints the facts behind a
problem: if they change after somebody sorted it, it comes back.
"""

import re

from backend.domain.admin.holds import MONEY_PAUSED
from backend.domain.admin.live import needs_review
from backend.domain.admin.rows import (
    DEAD, EARNED, WAITING_STAGES, group, last_ten, listed, ms, payout_methods, payout_target, text, whole,
)
from backend.domain.payments import visit_policy
from backend.domain.payments.finance.model import digest

MINUTE, HOUR, DAY = 60_000, 3_600_000, 86_400_000
RECENT = 30 * DAY
REVIEWS = {
    "multiple_captures": ("charged_twice", "Customer paid two times", "The same bill was paid more than once. One payment must go back."),
    "provider_dispute": ("bank_dispute", "Customer asked the bank for a refund", "The customer complained to the bank. Ajay must reply to the bank."),
    "duplicate_transfer": ("paid_twice", "Money may have gone two times", "Two payouts exist for one payment. Do not send again."),
}


def rupees(paise):
    sign, value = "-" if paise < 0 else "", abs(paise)
    whole_part, cents = str(value // 100), value % 100
    head, tail = whole_part[:-3], whole_part[-3:]
    head = re.sub(r"(?<=\d)(?=(\d\d)+$)", ",", head)
    return f"{sign}₹{head + ',' if head else ''}{tail}{f'.{cents:02d}' if cents else ''}"


class Problems:
    def __init__(self, snapshot, money, rents=(), deals=()):
        self.data, self.money, self.now, self.rows = snapshot, money, snapshot.now, []
        self.rents, self.deals = rents, deals
        self.visits_of = group(snapshot.visits, "brokerUid")

    def add(self, kind, subject, level, title, words, *, broker="", since=0, amount=None, action="none",
            can_sort=False, facts=(), money="", invoice="", line="", person=""):
        id = f"{kind}_{digest([kind, subject])}"
        mark = digest([kind, subject, *facts])
        saved = self.data.notes.get(id, {})
        self.rows.append({
            "id": id, "kind": kind, "level": level, "title": title, "text": words, "amountPaise": amount,
            "brokerUid": broker, "brokerName": self.data.name(broker) if broker else "", "moneyId": money,
            "invoiceId": invoice, "lineId": line, "personId": person, "action": action, "canSort": can_sort, "mark": mark, "sinceMs": since,
            "note": {"text": text(saved.get("note")), "by": text(saved.get("byName")), "atMs": ms(saved.get("atMs"))}
                    if saved.get("note") else None,
            "sorted": can_sort and saved.get("sorted") is True and saved.get("mark") == mark,
        })

    def who(self, uid):
        return self.data.name(uid) or "this broker"

    def all(self):
        for row in self.money:
            self.payment(row)
        self.payouts()
        self.payments_without_visits()
        self.payments_twice()
        self.grouped_amounts()
        for visit in self.data.visits:
            self.visit(visit)
        for uid in self.data.uids:
            self.broker(uid)
        self.shared_details()
        self.same_homes()
        self.monthly_rent()
        self.repairs()
        self.moving_in()
        return sorted(self.rows, key=lambda row: (row["sorted"], row["level"] != "urgent", row["sinceMs"] or self.now, row["id"]))

    # ----------------------------------------------------------------- money

    def payment(self, row):
        if row.get("real"):
            return self.real_payment(row)
        common = {"broker": row["brokerUid"], "money": row["id"], "invoice": row["invoiceId"], "since": row["atMs"]}
        visit = self.data.visit_queue(row["id"]) if row["purpose"] == "visit" else {}
        invoice = self.data.invoices.get(row["invoiceId"], {})
        review = text(invoice.get("review"))
        if review:
            kind, title, words = REVIEWS.get(review, (
                "needs_review", "Bank record does not match ours", "Money is on hold until Ajay checks this payment."))
            self.add(kind, row["id"], "urgent", title, words, amount=row["paidPaise"], action="open_money", facts=[review], **common)
        issue = text(self.data.queue.get(row["invoiceId"], {}).get("lastIssue")) or text(visit.get("lastIssue"))
        stuck = row["stage"] in ("ready", "checking") and issue and issue != MONEY_PAUSED and not review
        if stuck:
            self.add("payout_blocked", row["id"], "urgent", "Money is stuck",
                     f"The app could not send money to {row['brokerName'] or 'the broker'}. Reason for Ajay: {issue}",
                     amount=row["brokerGetsPaise"], action="check_again" if row["invoiceId"] else "open_money", facts=[issue], **common)
        waited = self.now - self.visit_ended(row["id"])
        if (row["purpose"] == "visit" and row["stage"] == "ready" and not row["invoiceId"] and not visit
                and waited > 15 * MINUTE and self.data.complete("invoices", "queue")):
            self.add("not_queued", row["id"], "urgent", "Broker money was never started",
                     "The visit is done but the money is not in the sending list. Tell Ajay.",
                     amount=row["brokerGetsPaise"], action="open_money", **common)
        if row["stage"] == "return_failed":
            self.add("return_failed", row["id"], "urgent", "Refund failed", "The customer did not get the money back. Tell Ajay.",
                     amount=row["returnedPaise"], action="open_money", **common)
        elif row["stage"] == "returning" and self.now - (self.visit_ended(row["id"]) or row["atMs"]) > DAY:
            self.add("return_slow", row["id"], "check", "Refund is taking long", "The refund started more than one day ago.",
                     amount=row["returnedPaise"], action="open_money", **common)
        if row["returnedPaise"] and row["sentPaise"]:
            self.add("returned_after_sent", row["id"], "urgent", "Refunded after broker was paid",
                     f"Customer got money back, but {self.who(row['brokerUid'])} also got money.",
                     amount=min(row["returnedPaise"], row["sentPaise"]), action="call_broker", **common)

    def real_payment(self, row):
        """Live money. The payment service retries by itself, so this only points at what needs a person."""
        common = {"broker": row["brokerUid"], "money": row["id"], "since": row["atMs"], "action": "open_money"}
        broker, waited = row["brokerName"] or "the broker", self.now - (self.visit_ended(row["id"]) or row["atMs"])
        if row["stage"] == "checking" and needs_review(self.data, self.visit_index()[row["id"]][0]):
            self.add("needs_review", row["id"], "urgent", "Payment needs a check in Razorpay",
                     "The app stopped because the payment did not match. Open Razorpay and check it. Do not pay again.",
                     amount=row["paidPaise"], **common)
        elif row["stage"] == "failed":
            self.add("payout_failed", row["id"], "urgent", f"Money did not reach {broker}",
                     "Razorpay could not send it. Check the payout in Razorpay.", amount=row["brokerGetsPaise"], **common)
        elif row["stage"] == "return_failed":
            self.add("return_failed", row["id"], "urgent", "Refund failed", "The customer did not get the money back. Check it in Razorpay.",
                     amount=row["returnedPaise"], **common)
        elif row["stage"] == "returning" and waited > DAY:
            self.add("return_slow", row["id"], "check", "Refund is taking long", "The refund started more than one day ago.",
                     amount=row["returnedPaise"], **common)
        elif row["stage"] in ("ready", "checking", "moving") and waited > (4 * DAY if row["stage"] == "moving" else DAY):
            self.add("payout_checking", row["id"], "check", "Money is slow to reach the bank",
                     f"{broker} is still waiting for this money. Check the payout in Razorpay.", amount=row["brokerGetsPaise"], **common)

    def visit_ended(self, id):
        visit = next((row for row in self.visit_index().get(id, [])), {})
        return ms(visit.get("doneAt")) or ms(visit.get("changedAtMs"))

    def visit_index(self):
        if not hasattr(self, "_visits"):
            self._visits = group(self.data.visits, "id")
        return self._visits

    def payouts(self):
        for line in self.data.transfers:
            id, uid, state = line["id"], text(line.get("recipientUid")), line.get("state")
            invoice = self.data.invoices.get(line.get("invoiceId"), {})
            money = invoice.get("sourceVisitId") or invoice.get("id", "")
            common = {"broker": uid if uid in self.data.uids else "", "money": money, "invoice": text(line.get("invoiceId")),
                      "line": id, "amount": whole(line.get("amountPaise"))}
            changed = ms(line.get("updatedAtMs"))
            started = ms(line.get("postedAtMs")) or changed
            if state == "failed":
                tries = len(line.get("retryRequests") or [])
                self.add("payout_failed", id, "urgent", f"Money did not reach {self.who(uid)}",
                         "The bank returned the payout. Check the bank details, then send again." if tries < 3
                         else "It failed many times. Ajay must ask the payment company.",
                         since=changed, action="retry_payout" if tries < 3 else "call_broker", facts=[tries], **common)
            elif state == "unknown" or state == "posting" and self.now - started > 15 * MINUTE:
                self.add("payout_checking", id, "urgent" if self.now - started > DAY else "check", "Bank has not answered yet",
                         "Do not pay again. Press check to ask the bank.", since=started, action="check_again", **common)
            elif state in ("processing", "releasing", "awaiting_settlement") and self.now - started > 4 * DAY:
                self.add("payout_checking", id, "check", "Money is slow to reach the bank",
                         "It was sent more than four days ago. Press check to ask the bank.", since=started, action="check_again", **common)
            live = state not in (*DEAD, "reserved", "failed")
            if live and self.data.complete("invoices") and invoice.get("status") not in ("captured", "refunded"):
                self.add("paid_no_payment", id, "urgent", "Money sent without a customer payment",
                         "We cannot find the customer payment for this payout. Tell Ajay.", since=started, action="open_broker", **common)
            visit = next(iter(self.visit_index().get(invoice.get("sourceVisitId"), [])), {})
            if live and visit and uid != visit.get("brokerUid"):
                self.add("wrong_person", id, "urgent", "Money went to the wrong person",
                         f"This visit belongs to {self.who(visit.get('brokerUid'))}, not {self.who(uid)}.",
                         since=started, action="open_money", **common)
            control = self.data.control(uid)
            sent = max(ms(line.get("postedAtMs")), ms(line.get("releasedAtMs")))
            if live and control.get("moneyPaused") is True and sent > ms(control.get("moneyPausedAtMs")) > 0:
                self.add("sent_while_paused", id, "urgent", "Money moved while it was paused",
                         f"Money for {self.who(uid)} was paused, but a payout still went.", since=sent, action="open_money", **common)
        for row in self.money:
            live = [line for line in self.data.lines.get(row["invoiceId"], [])
                    if line.get("role") == "broker" and line.get("state") not in (*DEAD, "reserved", "failed")]
            gone = sum(whole(line.get("amountPaise")) - whole(line.get("reversedPaise")) for line in live)
            if row["purpose"] == "visit" and gone > row["brokerGetsPaise"]:
                self.add("paid_twice", row["id"], "urgent", "Broker got too much money",
                         f"{self.who(row['brokerUid'])} should get {rupees(row['brokerGetsPaise'])}, but {rupees(gone)} went.",
                         broker=row["brokerUid"], since=row["atMs"], amount=gone - row["brokerGetsPaise"],
                         action="call_broker", money=row["id"], invoice=row["invoiceId"], facts=[gone])

    def payments_without_visits(self):
        if not self.data.complete("visits"):
            return
        for payment in self.data.payments:
            if payment.get("state") == "captured" and payment["id"] not in self.visit_index():
                self.add("paid_no_visit", payment["id"], "urgent", "Customer paid but has no visit",
                         f"{text(payment.get('customerName')) or 'A customer'} paid, but the visit is missing. Tell Ajay.",
                         broker=text(payment.get("brokerUid")), since=ms(payment.get("capturedAtMs")),
                         amount=whole(payment.get("amountPaise")), action="open_broker")

    def payments_twice(self):
        booked = {}
        for visit in self.data.visits:
            if visit.get("paymentStatus") == "captured" and visit.get("status") in ("booked", *EARNED):
                booked.setdefault((visit.get("customerUid"), visit.get("listingId"), visit.get("at")), []).append(visit)
        for key, visits in booked.items():
            if len(visits) > 1:
                visit = visits[0]
                self.add("charged_twice", list(key), "urgent", "Customer paid two times for one visit",
                         f"{text(visit.get('customerName')) or 'A customer'} booked the same home and time {len(visits)} times.",
                         broker=text(visit.get("brokerUid")), since=ms(visit.get("createdAtMs")),
                         amount=whole(visit.get("amountPaise")) * (len(visits) - 1), action="open_broker", can_sort=True,
                         facts=sorted(row["id"] for row in visits))

    def grouped_amounts(self):
        """The old no-profit rule applied only to legacy visits."""
        kept, spent = [], []
        for row in self.money:
            if row["purpose"] != "visit" or row["visitStatus"] == "booked" or row["stage"] == "returning":
                continue
            if any(v.get("allocationPolicy") == visit_policy.POLICY for v in self.visit_index().get(row["id"], [])):
                continue
            left = row["paidPaise"] - row["returnedPaise"] - row["brokerGetsPaise"]
            if row["feePaise"] is None:
                # The bank fee is not known yet. Only a larger gap is surely ours.
                if left > row["paidPaise"] * 3 // 100:
                    kept.append(left)
            elif left > row["feePaise"]:
                kept.append(left - row["feePaise"])
            elif left < row["feePaise"]:
                spent.append(row["feePaise"] - left)
        if kept:
            self.add("kept_money", "all", "check", "TrustKeyper kept some visit money",
                     f"{len(kept)} payments (no-show or late cancel) left money with us. Your rule is to keep nothing.",
                     amount=sum(kept), can_sort=True, facts=[len(kept), sum(kept)])
        if spent:
            self.add("paid_fee_ourselves", "all", "check", "TrustKeyper paid the bank fee",
                     f"In {len(spent)} payments the broker got the full amount and we paid the bank fee.",
                     amount=sum(spent), can_sort=True, facts=[len(spent), sum(spent)])

    # ---------------------------------------------------------------- visits

    def visit(self, visit):
        id, uid, at = visit["id"], text(visit.get("brokerUid")), ms(visit.get("at"))
        home, customer = self.data.home(visit.get("listingId")), text(visit.get("customerName")) or "the customer"
        common = {"broker": uid, "money": id if visit.get("paymentStatus") == "captured" else ""}
        paid = whole(visit.get("amountPaise")) if visit.get("paymentStatus") == "captured" else None
        booked = visit.get("status") == "booked"
        if booked and visit.get("brokerAbsence") == "reported":
            self.add("broker_absence", id, "check", "Review broker no-show",
                     "Check with both parties. Open the payment receipt to confirm or dismiss the report.",
                     since=ms(visit.get("brokerReportedAtMs")), amount=paid, **common)
        elif booked and at and self.now > at + 3 * HOUR:
            self.add("code_not_entered", id, "check", "Did this visit happen?",
                     f"{self.who(uid)} did not enter the code after the visit with {customer}.",
                     since=at, amount=paid, action="call_broker", can_sort=not paid, **common)
        if whole(visit.get("failedCodes")) >= 5 or ms(visit.get("codeLockUntil")) > self.now:
            self.add("code_wrong", id, "check", "Wrong visit code many times",
                     f"{self.who(uid)} typed a wrong code for {customer}. Ask if they really met.",
                     since=at, action="call_broker", can_sort=True, facts=[whole(visit.get("failedCodes"))], **common)
        done = ms(visit.get("doneAt"))
        if done and at - done > 2 * HOUR:
            self.add("code_early", id, "check", "Visit marked done too early",
                     f"The code was used {(at - done) // HOUR} hours before the visit time.",
                     since=done, action="call_broker", can_sort=True, facts=[done], **common)
        if visit.get("paymentStatus") == "free" and (whole(visit.get("amountPaise")) or whole(visit.get("brokerEntitlementPaise"))):
            self.add("free_with_money", id, "urgent", "Free visit has money on it", "This visit was free, but it shows money. Tell Ajay.",
                     since=at, amount=whole(visit.get("amountPaise")) or whole(visit.get("brokerEntitlementPaise")), action="open_broker", **common)
        listing = self.data.listings.get(visit.get("listingId"))
        if booked and at > self.now and self.data.complete("listings") and (not listing or listing.get("active", True) is not True):
            self.add("home_gone", id, "urgent" if at - self.now < DAY else "check", "Visit booked for a closed home",
                     f"{customer} has a visit, but the home is closed: {home}.", since=at, action="call_broker", can_sort=True, **common)
        phone = last_ten(self.data.profiles.get(uid, {}).get("phone"))
        if visit.get("customerUid") == uid or phone and last_ten(visit.get("customerPhone")) == phone:
            self.add("own_home", id, "check", "Broker booked own home", f"{self.who(uid)} is also the customer for {home}.",
                     since=ms(visit.get("createdAtMs")), amount=paid, action="call_broker", can_sort=True, **common)

    # --------------------------------------------------------------- brokers

    def broker(self, uid):
        profile, control, name = self.data.profiles.get(uid), self.data.control(uid), self.who(uid)
        user = self.data.users.get(uid, {})
        if (user and "broker" in self.data.roles(uid) and user.get("approvalStatus") not in ("approved", "rejected")
                and not self.data.paused(uid)):
            self.add("waiting_approval", uid, "check", f"{name} is waiting for approval" if self.data.name(uid) else "A broker is waiting for approval",
                     "Look at the details, then approve or reject the account.", broker=uid, since=ms(user.get("createdAt")), action="open_broker")
        visits = self.visits_of.get(uid, [])
        upcoming = [row for row in visits if row.get("status") == "booked" and ms(row.get("at")) > self.now]
        waiting = sum(max(0, row["brokerGetsPaise"] - row["sentPaise"]) for row in self.money
                      if row["brokerUid"] == uid and row["stage"] in WAITING_STAGES)
        if profile is None and user:
            pass  # A new sign-up that has not opened the app yet.
        elif profile is None and self.data.complete("brokers"):
            self.add("broker_missing", uid, "urgent" if waiting or upcoming else "check", "Broker account is gone",
                     "The profile was deleted, but homes, visits or money are still here.",
                     broker=uid, amount=waiting or None, action="open_broker", can_sort=not waiting, facts=[len(upcoming)])
        elif profile is not None:
            self.bank(uid, name, profile, control, waiting, upcoming)
        if control.get("bookingsStopped") is True and upcoming:
            self.add("stopped_with_visits", uid, "check", "Stopped broker still has visits",
                     f"{name} has {len(upcoming)} visits coming. Call the customers or let them finish.",
                     broker=uid, since=ms(control.get("bookingsStoppedAtMs")), action="open_broker", can_sort=True,
                     facts=sorted(row["id"] for row in upcoming))
        recent = [row for row in visits if ms(row.get("createdAtMs")) > self.now - RECENT]
        dropped = [row for row in recent if row.get("status") in ("cancelled", "noShow")]
        if len(dropped) >= 3 and len(dropped) * 5 >= len(recent) * 2:
            self.add("many_cancels", uid, "check", "Too many cancelled visits",
                     f"{name} cancelled or marked no-show {len(dropped)} of {len(recent)} visits in 30 days.",
                     broker=uid, action="call_broker", can_sort=True, facts=[len(dropped)])
        for customer, rows in group([row for row in recent if row.get("status") == "done" and whole(row.get("amountPaise"))], "customerUid").items():
            if customer and len(rows) >= 3:
                self.add("same_customer", [uid, customer], "check", "Same customer again and again",
                         f"{text(rows[0].get('customerName')) or 'One customer'} did {len(rows)} paid visits with {name} in 30 days.",
                         broker=uid, amount=sum(whole(row.get("amountPaise")) for row in rows), action="call_broker",
                         can_sort=True, facts=[len(rows)])

    def bank(self, uid, name, profile, control, waiting, upcoming):
        state = self.data.bank(uid)
        if state["state"] in ("verified", "waiting"):
            return
        if state["state"] == "problem":
            self.add("bank_problem", uid, "urgent" if waiting else "check", f"{name}'s bank needs a correction",
                     "Razorpay did not accept the bank details. Ask the broker to correct them in the app.",
                     broker=uid, amount=waiting or None, action="call_broker")
            return
        if state["state"] == "none":
            paid_soon = any(whole(row.get("amountPaise")) for row in upcoming)
            if waiting or paid_soon:
                self.add("no_bank", uid, "urgent" if waiting else "check", f"{name} has no bank saved",
                         "Ask the broker to add a bank or UPI in the app.", broker=uid, amount=waiting or None, action="call_broker")
            return
        main = payout_methods(profile)[0]
        if state["state"] == "changed":
            self.add("bank_changed", uid, "urgent", f"{name} changed the bank",
                     "Call the broker and confirm before more money goes.", broker=uid, since=ms(profile.get("updatedAt")),
                     action="check_bank", facts=[state["mark"]])
        holder = text(main.get("holder")) or text(main.get("name"))
        words = [{word for word in re.findall(r"\w+", value.lower()) if len(word) > 2} for value in (holder, text(profile.get("name")))]
        if all(words) and not words[0] & words[1] and state["state"] != "checked":
            self.add("bank_name", uid, "check", "Bank name is different", f"Bank is in the name of {holder}. Broker is {name}.",
                     broker=uid, action="check_bank", can_sort=True, facts=[state["mark"], holder])

    def shared_details(self):
        banks, phones = {}, {}
        for uid, profile in self.data.profiles.items():
            for target in {payout_target(row) for row in payout_methods(profile)} - {"", "|"}:
                banks.setdefault(target, []).append(uid)
            if last_ten(profile.get("phone")):
                phones.setdefault(last_ten(profile["phone"]), []).append(uid)
        for kind, shared, title, level in (("bank_shared", banks, "Two brokers use one bank", "urgent"),
                                           ("phone_shared", phones, "Two brokers use one phone", "check")):
            for uids in {tuple(sorted(value)) for value in shared.values() if len(value) > 1}:
                names = ", ".join(self.who(uid) for uid in uids[:3])
                self.add(kind, list(uids), level, title, f"{names} have the same {'bank' if kind == 'bank_shared' else 'phone number'}.",
                         broker=uids[0], action="open_broker", can_sort=True)

    def same_homes(self):
        seen = {}
        for id, row in self.data.listings.items():
            key = tuple(re.sub(r"\W+", "", text(row.get(field)).lower()) for field in ("t", "a"))
            if row.get("active", True) is True and all(key):
                seen.setdefault((*key, row.get("rent"), row.get("fl")), {}).setdefault(text(row.get("brokerUid")), id)
        for key, brokers in seen.items():
            if len(brokers) > 1:
                uids = sorted(brokers)
                self.add("same_home", list(key), "check", "Two brokers added the same home",
                         f"{self.data.home(brokers[uids[0]])}: {', '.join(self.who(uid) for uid in uids[:3])}.",
                         broker=uids[0], action="open_broker", can_sort=True, facts=uids)


    # ------------------------------------------------ rent, repairs, move-in

    def monthly_rent(self):
        for row in self.rents:
            common = {"broker": row["brokerUid"], "person": row["tenantId"], "action": "open_person"}
            tenant, late = row["tenantName"] or "The tenant", [month["month"] for month in row["months"] if month["state"] == "late"]
            if late:
                self.add("rent_late", row["id"], "urgent" if len(late) > 1 else "check", f"Rent is late: {tenant}",
                         f"{len(late)} {'month is' if len(late) == 1 else 'months are'} not marked as paid for {row['home']}. Ask {self.who(row['brokerUid'])}.",
                         amount=row["rentRupees"] * 100 * len(late), can_sort=True, facts=late, **common)
            part = [month for month in row["months"] if month["state"] == "part"]
            if part:
                self.add("rent_part", row["id"], "check", f"Rent is half paid: {tenant}",
                         f"Only a part came for {row['home']}.", can_sort=True, facts=[[month["month"], month["amountRupees"]] for month in part],
                         amount=sum(row["rentRupees"] - month["amountRupees"] for month in part) * 100, **common)
            kept = [month for month in row["months"] if row["brokerCollects"] and month["state"] == "paid"
                    and not month["ownerPaidMs"] and month["atMs"] and self.now - month["atMs"] > 7 * DAY]
            if kept:
                self.add("rent_not_passed", row["id"], "urgent", "Owner did not get the rent",
                         f"{self.who(row['brokerUid'])} got the rent for {row['home']} but did not mark it as sent to {row['ownerName'] or 'the owner'}.",
                         broker=row["brokerUid"], person=row["ownerId"], since=min(month["atMs"] for month in kept), action="open_person" if row["ownerId"] else "call_broker",
                         amount=sum(month["amountRupees"] or row["rentRupees"] for month in kept) * 100, can_sort=True,
                         facts=[month["month"] for month in kept])
            if row["endsMs"] and row["endsMs"] - self.now < 45 * DAY:
                over = row["endsMs"] + DAY < self.now
                self.add("agreement_ending", row["id"], "check", "Rent agreement is over" if over else "Rent agreement ends soon",
                         f"{tenant} at {row['home']}. Ask {self.who(row['brokerUid'])} if it will be renewed.",
                         since=row["endsMs"], can_sort=True, facts=[row["endsMs"]], **common)

    def repairs(self):
        for house in self.data.managed:
            for repair in listed(house.get("repairs")):
                at = ms(repair.get("createdAt"))
                if repair.get("status") != "closed" and at and self.now - at > 10 * DAY:
                    self.add("repair_open", [house["key"], repair.get("id")], "check", f"Repair is still open: {text(repair.get('title')) or 'repair'}",
                             f"{text(house.get('title')) or text(house.get('address')) or 'A home'} has waited {(self.now - at) // DAY} days.",
                             broker=house["brokerUid"], since=at, action="call_broker", can_sort=True, facts=[repair.get("status")])

    def moving_in(self):
        for row in self.deals:
            if not row["ended"] and row["waitingFor"] and self.now - row["lastMs"] > 3 * DAY:
                self.add("deal_stuck", row["id"], "check", f"Move-in is stuck: {row['home']}",
                         f"Step {row['stageNo']} of 10, {row['stage']}. Waiting for the {row['waitingFor']}.",
                         broker=row["brokerUid"], since=row["lastMs"], action="call_broker", can_sort=True, facts=[row["stageNo"], row["lastMs"]])


def find_problems(snapshot, money, rents=(), deals=()):
    return Problems(snapshot, money, rents, deals).all()
