"""Python port of email-diagnostics.js; callable/data contracts preserved."""

from backend.shared.compat import *

operations = construct(
    Set,
    array(
        [
            "requestEmailOtp",
            "verifyEmailOtp",
            "requestProfileEmailOtp",
            "verifyProfileEmailOtp",
        ]
    ),
)
codes = construct(
    Set,
    array(
        [
            "auth/insufficient-permission",
            "auth/invalid-credential",
            "auth/internal-error",
            "auth/invalid-argument",
            "auth/email-already-exists",
            "auth/user-not-found",
            "auth/project-not-found",
            "app/invalid-credential",
        ]
    ),
)
types = construct(
    Set, array(["Error", "FirebaseError", "FirebaseAuthError", "FirebaseAppError"])
)


def emailFailureMetadata(operation=UNDEFINED, error=UNDEFINED, *_extra):
    return obj(
        {
            "operation": (
                operation
                if truth(call(get(operations, "has", False), operation))
                else "unknown"
            )
        },
        {
            "code": (
                get(error, "code", False)
                if truth(
                    call(get(codes, "has", False), chain_end(get(error, "code", True)))
                )
                else "unknown"
            )
        },
        {
            "type": (
                get(error, "name", False)
                if truth(
                    call(get(types, "has", False), chain_end(get(error, "name", True)))
                )
                else "unknown"
            )
        },
    )
    return UNDEFINED
