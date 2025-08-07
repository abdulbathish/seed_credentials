import os
from dotenv import load_dotenv

load_dotenv()

def getenv_ci(var_name: str, default: str | None = None) -> str | None:
    """Get environment variable by name, case-insensitive (prefers exact case)."""
    return os.getenv(var_name) or os.getenv(var_name.upper()) or default

# Server
server_url = getenv_ci("server_url")

# Behavior flags
ssl_verify = (getenv_ci("ssl_verify", "true") or "true").lower() in ("y", "yes", "true", "1")
debug = (getenv_ci("debug", "false") or "false").lower() in ("y", "yes", "true", "1")

# Credentials (MOSIP Regproc)
regproc_app_id = getenv_ci("regproc_app_id")
regproc_client_id = getenv_ci("regproc_client_id")
regproc_secret_key = getenv_ci("regproc_secret_key")

# Credential request parameters
print_credential_type = getenv_ci("print_credential_type")
print_partner_id = getenv_ci("print_partner_id")
auth_credential_type = getenv_ci("auth_credential_type")
auth_partner_id = getenv_ci("auth_partner_id")
auth_recepiant = getenv_ci("auth_recepiant")
auth_user = getenv_ci("auth_user")

