"""infrastructure / firebase / secrets: one infrastructure responsibility."""

from firebase_functions import params


def defineSecret(name, *_):
    return params.SecretParam(name)
