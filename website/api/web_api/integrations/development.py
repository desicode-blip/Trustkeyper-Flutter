class MemorySms:
    def __init__(self):
        self.sent = {}

    def send_otp(self, phone, code):
        self.sent[phone] = code


class MemoryEmail:
    def __init__(self):
        self.sent = []

    def send(self, **message):
        self.sent.append(message)
