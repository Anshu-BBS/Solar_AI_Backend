import os
import shutil
from abc import ABC, abstractmethod
from typing import Optional, BinaryIO
from app.config import settings

class StorageBackend(ABC):
    @abstractmethod
    def save_file(self, relative_key: str, file_obj: BinaryIO) -> str:
        pass

    @abstractmethod
    def save_bytes(self, relative_key: str, data: bytes) -> str:
        pass

    @abstractmethod
    def get_file_path(self, relative_key: str) -> Optional[str]:
        pass

    @abstractmethod
    def read_bytes(self, relative_key: str) -> Optional[bytes]:
        pass

    @abstractmethod
    def delete_file(self, relative_key: str) -> bool:
        pass

class LocalStorage(StorageBackend):
    def __init__(self, base_dir: str):
        self.base_dir = os.path.abspath(base_dir)
        os.makedirs(self.base_dir, exist_ok=True)

    def _resolve_path(self, relative_key: str) -> str:
        clean_key = relative_key.lstrip("/\\")
        full_path = os.path.join(self.base_dir, clean_key)
        os.makedirs(os.path.dirname(full_path), exist_ok=True)
        return full_path

    def save_file(self, relative_key: str, file_obj: BinaryIO) -> str:
        target_path = self._resolve_path(relative_key)
        with open(target_path, "wb") as f:
            shutil.copyfileobj(file_obj, f)
        return relative_key

    def save_bytes(self, relative_key: str, data: bytes) -> str:
        target_path = self._resolve_path(relative_key)
        with open(target_path, "wb") as f:
            f.write(data)
        return relative_key

    def get_file_path(self, relative_key: str) -> Optional[str]:
        target_path = os.path.join(self.base_dir, relative_key.lstrip("/\\"))
        if os.path.exists(target_path):
            return target_path
        return None

    def read_bytes(self, relative_key: str) -> Optional[bytes]:
        target_path = self.get_file_path(relative_key)
        if target_path and os.path.exists(target_path):
            with open(target_path, "rb") as f:
                return f.read()
        return None

    def delete_file(self, relative_key: str) -> bool:
        target_path = self.get_file_path(relative_key)
        if target_path and os.path.exists(target_path):
            os.remove(target_path)
            return True
        return False

def get_storage() -> StorageBackend:
    # Factory returning configured storage provider
    if settings.STORAGE_TYPE == "local":
        return LocalStorage(settings.STORAGE_LOCAL_DIR)
    else:
        # Fallback to local if S3 credentials not provided
        return LocalStorage(settings.STORAGE_LOCAL_DIR)

storage = get_storage()
