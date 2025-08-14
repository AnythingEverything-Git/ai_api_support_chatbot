# utils/log_handler.py
import os
from pathlib import Path
from typing import List

# Resolve default: <project>/utils/logs.txt  (override with LOG_FILE_PATH env)
_PROJECT_ROOT = Path(__file__).resolve().parents[1]
LOG_FILE_PATH = Path(os.getenv("LOG_FILE_PATH", _PROJECT_ROOT / "utils" / "logs.txt"))

def fetch_logs(transaction_id: str, case_insensitive: bool = True, max_lines: int = 400) -> List[str]:
    """
    Return lines from logs.txt that contain the transaction_id substring.
    - case-insensitive match by default
    - safe if file missing (returns [])
    """
    if not transaction_id:
        return []
    if not LOG_FILE_PATH.exists():
        return []

    needle = transaction_id.lower() if case_insensitive else transaction_id
    out: List[str] = []
    with LOG_FILE_PATH.open("r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            hay = line.lower() if case_insensitive else line
            if needle in hay:
                out.append(line.rstrip("\n"))
                if len(out) >= max_lines:
                    break
    return out

# if __name__ == "__main__":
#     logs = fetch_logs("logs.txt", "TX12345")
#     print("\n".join(logs))