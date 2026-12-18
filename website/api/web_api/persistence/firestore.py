from datetime import timezone
import hashlib


class FirestoreStore:
    def __init__(self, project, clock, client=None):
        from google.cloud import firestore

        self.client = client or firestore.Client(project=project)
        self.clock = clock

    def get_otp(self, key):
        snapshot = self.client.collection("web_otp").document(key).get()
        return snapshot.to_dict() if snapshot.exists else None

    def mutate_otp(self, key, handler):
        from google.cloud import firestore

        reference = self.client.collection("web_otp").document(key)

        @firestore.transactional
        def execute(transaction):
            snapshot = reference.get(transaction=transaction)
            record, result = handler(snapshot.to_dict() if snapshot.exists else None)
            if record is None:
                if snapshot.exists:
                    transaction.delete(reference)
            else:
                transaction.set(reference, record)
            return result

        return execute(self.client.transaction())

    def hit(self, bucket):
        from google.cloud import firestore

        key = hashlib.sha256(
            (
                bucket
                + "|"
                + self.clock().astimezone(timezone.utc).strftime("%Y%m%d%H")
            ).encode()
        ).hexdigest()
        reference = self.client.collection("web_rate").document(key)

        @firestore.transactional
        def execute(transaction):
            snapshot = reference.get(transaction=transaction)
            count = (snapshot.to_dict() or {}).get("count", 0) + 1
            transaction.set(reference, {"count": count})
            return count

        return execute(self.client.transaction())

    def save_lead(self, request_id, lead):
        from google.api_core.exceptions import AlreadyExists

        try:
            self.client.collection("web_leads").document(request_id).create(lead)
            return True
        except AlreadyExists:
            return False
