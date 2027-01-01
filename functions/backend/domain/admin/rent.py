"""Monthly rent, worked out from what each broker marked for a managed house.

The marks are the broker's own words, not a bank record. Amounts are rupees,
months are "yyyy-MM" in India time, and the rules match the broker app.
"""

from datetime import date, datetime, timedelta, timezone

from backend.domain.admin.rows import group, listed, ms, record, text, whole

INDIA = timezone(timedelta(hours=5, minutes=30))
MONTHS_BACK = 12


def india(at):
    return datetime.fromtimestamp(at / 1000, INDIA)


def iso_day(value):
    try:
        return date.fromisoformat(text(value)[:10])
    except ValueError:
        return None


def day_ms(day):
    return int(datetime(day.year, day.month, day.day, tzinfo=INDIA).timestamp() * 1000) if day else 0


def month_index(day):
    return day.year * 12 + day.month - 1


def month_key(index):
    return f"{index // 12}-{index % 12 + 1:02d}"


def rupees(value):
    return int(value) if type(value) in (int, float) else 0


def has_tenant(house):
    return bool(text(house.get("tenantName")) or text(house.get("tenantPhone")))


def late_day(profile):
    saved = record(profile.get("reminders")).get("lateDay")
    return min(28, max(1, saved)) if type(saved) is int else 5


def marks(house, kind):
    return group([row for row in listed(house.get("paid")) if text(row.get("kind")) == kind], "month")


def month_rows(house, profile, now):
    """Newest month first. Nothing before the tenant's agreement or after its end."""
    rent = rupees(house.get("rent"))
    if not has_tenant(house) or rent <= 0:
        return []
    today = india(now).date()
    created = india(ms(house.get("createdAt"))).date() if ms(house.get("createdAt")) else today
    first = iso_day(house.get("agreementStart")) or iso_day(house.get("signedOn")) or created
    end = iso_day(house.get("agreementEnd"))
    current = month_index(today)
    paid, sent, fees = (marks(house, kind) for kind in ("rent", "payout", "fee"))
    rows = []
    for index in range(current, max(month_index(first), current - MONTHS_BACK) - 1, -1):
        if end and index > month_index(end):
            continue
        key = month_key(index)
        entries, sends = paid.get(key, []), sent.get(key, [])
        amount = sum(rupees(row.get("amount")) for row in entries)
        if entries:
            state = "part" if 0 < amount < rent else "paid"
        else:
            state = "due" if index == current and today.day <= late_day(profile) else "late"
        rows.append({
            "month": key, "state": state, "amountRupees": amount, "atMs": max([ms(row.get("at")) for row in entries], default=0),
            "note": next((text(row.get("note")) for row in entries if text(row.get("note"))), ""),
            "ownerPaidMs": max([ms(row.get("at")) for row in sends], default=0),
            "ownerRupees": sum(rupees(row.get("amount")) for row in sends), "feePaid": bool(fees.get(key)),
        })
    return rows


def missing_rupees(rent, months):
    return sum(rent - (row["amountRupees"] if row["state"] == "part" else 0)
               for row in months if row["state"] in ("late", "part"))


def house_title(house):
    return text(house.get("title")) or text(house.get("address")) or "Home without a name"


def rent_rows(snapshot, book):
    rows = []
    for house in snapshot.managed:
        uid = house["brokerUid"]
        months = month_rows(house, snapshot.profiles.get(uid, {}), snapshot.now)
        if not months:
            continue
        rent = rupees(house.get("rent"))
        rows.append({
            "id": house["key"], "brokerUid": uid, "brokerName": snapshot.name(uid), "home": house_title(house),
            "tenantId": book.find("tenant", "", house.get("tenantPhone"), house["key"]), "tenantName": text(house.get("tenantName")),
            "ownerId": book.find("owner", "", house.get("ownerPhone"), house["key"]), "ownerName": text(house.get("ownerName")),
            "rentRupees": rent, "rentDay": whole(house.get("rentDay")) or 1, "brokerCollects": house.get("collectsRent") is True,
            "endsMs": day_ms(iso_day(house.get("agreementEnd"))), "months": months,
            "lateMonths": sum(row["state"] == "late" for row in months), "missingRupees": missing_rupees(rent, months),
        })
    return sorted(rows, key=lambda row: (-row["lateMonths"], -row["missingRupees"], row["home"].lower(), row["id"]))
