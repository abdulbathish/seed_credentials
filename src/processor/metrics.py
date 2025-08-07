from collections import defaultdict
from threading import Lock
from typing import Dict, Optional


class Metrics:
    def __init__(self) -> None:
        self.data = {
            'auth_vid': {'total': 0, 'success': 0, 'failed': 0, 'errors': defaultdict(int)},
            'auth_uin': {'total': 0, 'success': 0, 'failed': 0, 'errors': defaultdict(int)},
            'print': {'total': 0, 'success': 0, 'failed': 0, 'errors': defaultdict(int)},
        }
        self.lock = Lock()

    def update(self, request_type: str, success: bool, error_msg: Optional[str] = None) -> None:
        with self.lock:
            self.data[request_type]['total'] += 1
            if success:
                self.data[request_type]['success'] += 1
            else:
                self.data[request_type]['failed'] += 1
                self.data[request_type]['errors'][error_msg or 'UNKNOWN_ERROR'] += 1

