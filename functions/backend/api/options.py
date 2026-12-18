"""Deployment limits only; business rules and provider credentials live elsewhere."""

STANDARD = {
    "region": "asia-south1",
    "invoker": "public",
    "maxInstances": 3,
    "timeoutSeconds": 30,
}
DOCUMENT = {**STANDARD, "timeoutSeconds": 120, "memory": "256MiB"}
IMPORT = {**DOCUMENT, "cpu": "gcf_gen1", "memory": "512MiB", "concurrency": 1}
COPY = {**DOCUMENT, "memory": "512MiB", "concurrency": 1}
