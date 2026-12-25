"""Configuration shared by the two UDA training services."""
import os
from urllib.parse import urlsplit

from psycopg.conninfo import conninfo_to_dict


def require_setting(name):
    value = os.getenv(name, "").strip()
    if not value:
        raise RuntimeError(f"{name} is required for UDA training.")
    return value


def validate_training_settings(database_setting, peer_setting):
    operational = conninfo_to_dict(require_setting(database_setting))
    register = conninfo_to_dict(require_setting("MASTER_REGISTER_DATABASE_URL"))
    operational_name = operational.get("dbname", "")
    valid_operations_name = (
        operational_name == "uda_database_system"
        or operational_name == "uda_training"
        or operational_name.startswith("uda_training_")
    )
    if not valid_operations_name or operational_name == register.get("dbname"):
        raise RuntimeError("Use the dedicated UDA operations database, separate from the staging register.")
    if require_setting("ELECTION_ID") != "UDA_INTERNAL_NOMINATIONS_TRAINING":
        raise RuntimeError("The UDA training election ID is required.")
    peer = urlsplit(require_setting(peer_setting))
    if peer.scheme != "https" or not (peer.hostname or "").startswith("uda-") or peer.username or peer.password:
        raise RuntimeError(f"{peer_setting} must be the dedicated UDA training service URL.")
    for setting in ("FLASK_SECRET_KEY", "AGENT_SSO_SECRET"):
        if len(require_setting(setting)) < 32:
            raise RuntimeError(f"Set a separate secret of at least 32 characters for {setting}.")


def lookup_uda_voter(master_register, *, national_id=None, serial_no=None):
    """Find an active master voter by a UDA serial or retrieve their UDA serial."""
    if serial_no is not None:
        column, value = "serial.uda_serial", str(serial_no).strip().upper()
    elif national_id is not None:
        column, value = "voter.national_id", str(national_id).strip()
    else:
        raise ValueError("A voter identifier is required.")
    with master_register.connect() as conn:
        return conn.execute(
            f"""SELECT voter.*, serial.uda_serial
                FROM public.master_voters AS voter
                JOIN public.uda_voter_serials AS serial USING (national_id)
                WHERE voter.active AND {column} = %s""",
            (value,),
        ).fetchone()
