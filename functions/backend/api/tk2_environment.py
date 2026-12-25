"""Resolve one Firebase target for discovery and request handling."""
import json

PRODUCTION = "trustkeyper"
STAGING = "trustkeyper-app-staging"
STAGING_SITE = "https://trustkeyper-tk2-staging.web.app"
PRODUCTION_SITE = "https://app.trustkeyper.com"


def target(env):
    projects = {env[k] for k in ("GCLOUD_PROJECT", "GOOGLE_CLOUD_PROJECT") if env.get(k)}
    if len(projects) != 1:
        return ""
    project = projects.pop()
    config = env.get("FIREBASE_CONFIG", "")
    if config:
        try:
            settings = json.loads(config)
        except (TypeError, ValueError):
            return ""
        if not isinstance(settings, dict) or settings.get("projectId", project) != project:
            return ""
    if project == PRODUCTION and any(value for key, value in env.items()
                                     if key.endswith("_EMULATOR_HOST") or key == "FUNCTIONS_EMULATOR"):
        return ""
    return project


def sandbox(env):
    project = target(env)
    return project == STAGING or project.startswith("demo-")


def preview_site(env):
    project = target(env)
    if project == STAGING:
        return STAGING_SITE
    # Explicit opt-in only after the production tenant site is connected.
    if project == PRODUCTION and env.get("TK2_WEB_URL") == PRODUCTION_SITE + "/":
        return PRODUCTION_SITE
    return None


def reminders_enabled(env):
    return sandbox(env) or (
        target(env) == PRODUCTION and env.get("TK2_PRODUCTION_REMINDERS") == "enabled"
    )
