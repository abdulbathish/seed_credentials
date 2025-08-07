import hashlib


def get_salt_id(idvid, substrig_len=3):
    """
    Calculate salt ID using the same logic as SaltUtil.getIdvidHashModulo()
    
    Args:
        idvid (str): The ID to calculate salt for
        substrig_len (int): Salt key length (default 3)
    
    Returns:
        int: The salt ID to use
    """
    # Step 1: Create SHA-256 hash of the ID
    id_bytes = idvid.encode('utf-8')
    hash_object = hashlib.sha256(id_bytes)
    id_plain_hash = hash_object.hexdigest()
    
    # Step 2: Take last N characters of the hash
    hex_substring = get_substring(id_plain_hash, substrig_len)
    
    # Step 3: Convert hex to decimal
    hex_to_decimal = int(hex_substring, 16)
    
    # Step 4: Convert to string and take last N digits
    decimal_str = str(hex_to_decimal)
    
    # Step 5: Take last N digits
    result = get_substrin_int(decimal_str, substrig_len, 10)
    
    return result


def get_substrin_int(string, substrig_len, radix):
    """Take last N characters and convert to integer with given radix"""
    hex_substring = get_substring(string, substrig_len)
    return int(hex_substring, radix)


def get_substring(string, substrig_len):
    """Take last N characters of string"""
    length = len(string)
    return string[length - substrig_len:] if length > substrig_len else string 