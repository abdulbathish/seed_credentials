from datetime import datetime
import hashlib
from typing import Dict, Optional

from src import config as conf
from src.uin_hash_salt import salt
from src.salt_utils import get_salt_id
from src.utils.app_logger import debug
from src.utils.app_helper import rid_to_center_timestamp


def prepare_auth_request(id_value: str, token_id: str, id_type: str, uin_for_salt: Optional[str] = None) -> Dict:
    salt_calculation_id = uin_for_salt if id_type == 'VID' and uin_for_salt else id_value
    salt_id = get_salt_id(salt_calculation_id, substrig_len=3)
    salt_value = salt.get(str(salt_id))
    if not salt_value:
        raise ValueError(f"Salt not found for salt_id {salt_id}")
    id_hash = hashlib.sha256(f"{id_value}{salt_value}".encode()).hexdigest().upper()
    current_time = datetime.now().strftime('%Y-%m-%dT%H:%M:%S.%f')[:-3] + 'Z'
    request = {
        "id": id_value,
        "credentialType": conf.auth_credential_type,
        "issuer": conf.auth_partner_id,
        "recepiant": conf.auth_recepiant,
        "user": conf.auth_user,
        "encrypt": False,
        "sharableAttributes": [],
        "additionalData": {
            "SALT": salt_value,
            "MODULO": str(salt_id),
            "id_hash": id_hash,
            "TOKEN": token_id,
            "timestamp": current_time,
            "expiry_timestamp": "9999-12-31T23:59:59.999Z",
            "idType": id_type
        }
    }
    debug(f"Auth request prepared for {id_type}: {request}")
    return request


def prepare_print_request(rid: str, vid: str) -> Dict:
    center_id, timestamp = rid_to_center_timestamp(rid)
    encryption_key = vid[:6] if vid else ""
    request = {
        "id": vid,
        "credentialType": conf.print_credential_type,
        "issuer": conf.print_partner_id,
        "recepiant": "",
        "user": "",
        "encrypt": False,
        "encryptionKey": encryption_key,
        "sharableAttributes": [],
        "additionalData": {
            "centerId": center_id,
            "creationDate": timestamp,
            "registrationId": rid,
            "templateTypeCode": "RPR_UIN_CARD_TEMPLATE"
        }
    }
    debug(f"Print request prepared: {request}")
    return request

