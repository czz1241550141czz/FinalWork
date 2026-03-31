import hashlib
import json
from pathlib import Path
from typing import Any


def _hash_password(raw: str) -> str:
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


class LocalUserManager:
    def __init__(self, users_file: str | Path):
        self.users_file = Path(users_file)
        self.users_file.parent.mkdir(parents=True, exist_ok=True)
        self._ensure_defaults()

    def _ensure_defaults(self) -> None:
        if self.users_file.exists():
            return
        default_users = {
            "admin": {
                "username": "admin",
                "password_hash": _hash_password("admin"),
                "role": "admin",
                "name": "System Admin",
            },
            "user": {
                "username": "user",
                "password_hash": _hash_password("user"),
                "role": "user",
                "name": "Normal User",
            },
        }
        self.users_file.write_text(json.dumps(default_users, ensure_ascii=False, indent=2), encoding="utf-8")

    def _read_users(self) -> dict[str, Any]:
        return json.loads(self.users_file.read_text(encoding="utf-8"))

    def verify(self, username: str, password: str) -> dict[str, Any] | None:
        users = self._read_users()
        user = users.get(username)
        if not user:
            return None
        if user.get("password_hash") != _hash_password(password):
            return None
        return {
            "username": user["username"],
            "role": user["role"],
            "name": user.get("name", user["username"]),
        }
