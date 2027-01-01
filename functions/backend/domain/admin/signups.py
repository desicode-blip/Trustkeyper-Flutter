"""Every login and how far its sign-up got.

A broker stays here until the account, the approval and the bank are all done,
so nobody gets lost half-way. Logins with no details at all are shown too.
"""

from backend.domain.admin.people import journey
from backend.domain.admin.rows import ms, text


def account(snapshot, uid):
    """Login facts an admin may act on."""
    user, login, control = snapshot.users.get(uid, {}), snapshot.logins.get(uid, {}), snapshot.control(uid)
    profile = snapshot.profiles.get(uid, {})
    closure = user.get("accountClosure") if isinstance(user.get("accountClosure"), dict) else {}
    approval = text(user.get("approvalStatus")) or ("pending" if user and "broker" in snapshot.roles(uid) else "")
    return {
        "uid": uid, "hasLogin": bool(login) or not snapshot.logins_known, "roles": snapshot.roles(uid), "approval": approval,
        "rejectedReason": text(user.get("rejectionReason")) if approval == "rejected" else "",
        "paused": snapshot.paused(uid), "pausedReason": text(control.get("accountPausedReason")),
        "closing": text(closure.get("status")) if closure.get("status") in ("closing", "closed", "restoring") else "",
        "email": text(user.get("email")) or text(login.get("email")), "phone": text(user.get("phone")) or text(login.get("phone")) or text(profile.get("phone")),
        "createdMs": ms(user.get("createdAt")) or ms(login.get("createdMs")), "lastSeenMs": ms(login.get("lastSeenMs")),
        "isAdmin": "admin" in snapshot.roles(uid),
    }


def signup_steps(snapshot, uid):
    user, login = snapshot.users.get(uid, {}), snapshot.logins.get(uid, {})
    facts, bank = account(snapshot, uid), snapshot.bank(uid)
    name = snapshot.name(uid)
    steps = [("Phone or email checked", bool(facts["phone"] or facts["email"]), facts["createdMs"], facts["phone"] or facts["email"]),
             ("Name and details", bool(name and (user or uid in snapshot.profiles)), user.get("createdAt"), name)]
    # Old staging brokers have no account record, so nobody can approve them.
    if user or snapshot.mode == "live":
        steps.append(("Approved by TrustKeyper", facts["approval"] == "approved", user.get("approvedAt"),
                      f"Rejected. {facts['rejectedReason']}".strip() if facts["approval"] == "rejected" else ""))
    added = bank["state"] != "none" or snapshot.has_payout(uid)
    steps.append(("Bank added", added, 0, bank["summary"]))
    if snapshot.mode == "live":
        steps.append(("Bank checked by Razorpay", bank["state"] == "verified", 0,
                      "Razorpay needs a correction" if bank["state"] == "problem" else ""))
    return journey(steps, strict=True)


def signup_rows(snapshot, known):
    """`known` holds logins that already show up as a tenant, owner or visitor."""
    rows = []
    for uid in {*snapshot.uids, *snapshot.users, *snapshot.logins}:
        roles = snapshot.roles(uid)
        broker = uid in snapshot.uids or "broker" in roles
        if snapshot.erased(uid) or "admin" in roles or not broker and (roles or uid in known):
            continue
        facts = account(snapshot, uid)
        if facts["closing"]:
            continue
        steps = signup_steps(snapshot, uid) if broker else journey([
            ("Phone or email checked", True, facts["createdMs"], facts["phone"] or facts["email"]),
            ("Name and details", False, 0, "")], strict=True)
        current = next((step for step in steps if step["state"] == "now"), None)
        if not current:
            continue
        rows.append({
            "uid": uid, "role": "broker" if broker else "", "name": snapshot.name(uid), "phone": facts["phone"], "email": facts["email"],
            "approval": facts["approval"], "paused": facts["paused"], "createdMs": facts["createdMs"],
            "lastSeenMs": max(facts["lastSeenMs"], facts["createdMs"]), "stuckAt": current["title"],
            "stepsDone": sum(step["state"] == "done" for step in steps), "steps": steps,
        })
    return sorted(rows, key=lambda row: (-row["createdMs"], row["uid"]))


def broker_journey(snapshot, uid, money, tenants, owners):
    """Sign-up, then the first time each part of the work happened."""
    visits = [row for row in snapshot.visits if row.get("brokerUid") == uid and row.get("status") == "done"]
    homes = snapshot.listings_of.get(uid, [])
    sent = [row for row in money if row["sentPaise"]]
    living = [row for row in tenants if row["group"] == "living"]
    steps = [(row["title"], row["state"] == "done", row["atMs"], row["text"]) for row in signup_steps(snapshot, uid)]
    steps += [
        ("First home added", bool(homes), 0, f"{len(homes)} now" if homes else ""),
        ("First owner added", bool(owners), min((row["createdMs"] for row in owners if row["createdMs"]), default=0), f"{len(owners)} now" if owners else ""),
        ("First tenant added", bool(tenants), min((row["createdMs"] for row in tenants if row["createdMs"]), default=0), f"{len(tenants)} now" if tenants else ""),
        ("First visit done", bool(visits), min((ms(row.get("doneAt")) for row in visits), default=0), f"{len(visits)} now" if visits else ""),
        ("First money received", bool(sent), min((row["atMs"] for row in sent), default=0), ""),
        ("First tenant moved in", bool(living), 0, f"{len(living)} now" if living else ""),
    ]
    return journey(steps, strict=True)
