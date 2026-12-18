"""infrastructure / firebase / app: one infrastructure responsibility."""

import json
import os
import firebase_admin
from firebase_admin import credentials


def initializeApp(*_):
    if not firebase_admin._apps:
        project = os.environ.get("GCLOUD_PROJECT") or os.environ.get(
            "GOOGLE_CLOUD_PROJECT"
        )
        configuration = os.environ.get("FIREBASE_CONFIG", "")
        settings = json.loads(configuration) if configuration.startswith("{") else {}
        if project:
            settings.setdefault("projectId", project)
        credential = None
        if (project or "").startswith("demo-") and os.environ.get(
            "FIRESTORE_EMULATOR_HOST", ""
        ).startswith("127.0.0.1:"):
            from google.auth.credentials import AnonymousCredentials

            class EmulatorCredential(credentials.Base):
                def get_credential(self):
                    return AnonymousCredentials()

            credential = EmulatorCredential()
        firebase_admin.initialize_app(credential=credential, options=settings or None)
    return firebase_admin.get_app()


def getApps(*_):
    return list(firebase_admin._apps.values())
