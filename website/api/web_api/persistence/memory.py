from copy import deepcopy
from datetime import timezone
from threading import RLock


class MemoryStore:
    def __init__(self, clock):
        self.clock = clock
        self.otps = {}
        self.counters = {}
        self.leads = {}
        self.lock = RLock()

    def get_otp(self, key):
        with self.lock:
            return deepcopy(self.otps.get(key))

    def mutate_otp(self, key, handler):
        with self.lock:
            record, result = handler(deepcopy(self.otps.get(key)))
            if record is None:
                self.otps.pop(key, None)
            else:
                self.otps[key] = record
            return result

    def hit(self, bucket):
        with self.lock:
            key = (
                bucket
                + "|"
                + self.clock().astimezone(timezone.utc).strftime("%Y%m%d%H")
            )
            self.counters[key] = self.counters.get(key, 0) + 1
            return self.counters[key]

    def save_lead(self, request_id, lead):
        with self.lock:
            if request_id in self.leads:
                return False
            self.leads[request_id] = deepcopy(lead)
            return True
