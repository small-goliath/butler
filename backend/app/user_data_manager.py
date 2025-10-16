import os
import json
import logging
from cryptography.fernet import Fernet
from fastapi import HTTPException

from app.config import Settings

logger = logging.getLogger(__name__)

USER_DATA_DIR = "user_data"

def get_user_data_path(email: str) -> str:
    """사용자 데이터 파일 경로를 반환합니다."""
    return os.path.join(USER_DATA_DIR, f"{email}.json")

def get_cipher_suite(settings: Settings) -> Fernet:
    return Fernet(settings.SECRET_KEY.encode())

def save_user_credentials(email: str, key_type: str, key_value: str, settings: Settings):
    """사용자의 인증 정보를 암호화하여 저장합니다."""
    if not os.path.exists(USER_DATA_DIR):
        os.makedirs(USER_DATA_DIR)

    cipher_suite = get_cipher_suite(settings)
    encrypted_key = cipher_suite.encrypt(key_value.encode()).decode()

    file_path = get_user_data_path(email)
    
    data = {}
    if os.path.exists(file_path):
        try:
            with open(file_path, 'r') as f:
                data = json.load(f)
        except (IOError, json.JSONDecodeError) as e:
            logger.error(f"사용자 데이터 파일을 읽는 중 오류 발생 ({email}): {e}")
            # 파일이 손상되었을 경우를 대비해 초기화
            data = {}

    data[key_type] = encrypted_key
    
    try:
        with open(file_path, 'w') as f:
            json.dump(data, f)
        logger.info(f"사용자({email})의 '{key_type}' 정보를 성공적으로 저장했습니다.")
    except IOError as e:
        logger.error(f"사용자 데이터 파일을 쓰는 중 오류 발생 ({email}): {e}")
        raise HTTPException(status_code=500, detail="사용자 정보를 저장하는 데 실패했습니다.")


def load_user_credentials(email: str, key_type: str, settings: Settings) -> str | None:
    """사용자의 암호화된 인증 정보를 복호화하여 반환합니다."""
    file_path = get_user_data_path(email)
    if not os.path.exists(file_path):
        return None

    try:
        with open(file_path, 'r') as f:
            data = json.load(f)
    except (IOError, json.JSONDecodeError) as e:
        logger.error(f"사용자 데이터 파일을 읽는 중 오류 발생 ({email}): {e}")
        return None

    encrypted_key = data.get(key_type)
    if not encrypted_key:
        return None

    try:
        cipher_suite = get_cipher_suite(settings)
        decrypted_key = cipher_suite.decrypt(encrypted_key.encode()).decode()
        return decrypted_key
    except Exception as e:
        logger.error(f"사용자({email})의 '{key_type}' 정보 복호화 중 오류 발생: {e}")
        # 복호화 실패 시 보안을 위해 None 반환
        return None
