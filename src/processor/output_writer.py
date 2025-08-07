import json
import os
from threading import Lock
from typing import Dict, List


class OutputWriter:
    def __init__(self, output_dir: str, chunk_size: int = 1000) -> None:
        self.output_dir = output_dir
        self.chunk_size = chunk_size
        self.results_buffer: List[Dict] = []
        self.buffer_lock = Lock()
        self.current_chunk = 1
        self.output_files: List[str] = []

    def write_chunk(self, results: List[Dict], force: bool = False) -> None:
        with self.buffer_lock:
            self.results_buffer.extend(results)
            if len(self.results_buffer) >= self.chunk_size or force:
                chunk_file = os.path.join(self.output_dir, f'results_chunk_{self.current_chunk:04d}.json')
                with open(chunk_file, 'w') as f:
                    json.dump(self.results_buffer, f, indent=2)
                self.output_files.append(chunk_file)
                self.current_chunk += 1
                self.results_buffer = []

    def write_batch(self, batch_results: List[Dict], batch_num: int) -> str | None:
        if not batch_results:
            return None
        output_file = os.path.join(self.output_dir, f'results_batch_{batch_num:04d}.json')
        with open(output_file, 'w') as f:
            json.dump(batch_results, f, indent=2)
        self.output_files.append(output_file)
        return output_file

