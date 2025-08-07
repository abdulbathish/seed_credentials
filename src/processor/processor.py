import gc
import os
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from threading import Lock
from typing import Dict, List, Optional

import psutil

from src import config as conf
from src.api import APIClient
from src.processor.metrics import Metrics
from src.processor.output_writer import OutputWriter
from src.processor.request_builders import prepare_auth_request, prepare_print_request
from src.utils.app_helper import get_memory_usage
from src.utils.app_logger import info, error


class Processor:
    def __init__(self, token: str, server: str, max_workers: Optional[int] = None,
                 batch_size: int = 1000, generate_graphs: bool = True,
                 output_prefix: Optional[str] = None,
                 retry_count: int = 3, retry_delay: float = 0.1, timeout_seconds: int = 30,
                 chunk_size: int = 1000, progress_interval_seconds: float = 10,
                 gc_interval_seconds: float = 60, pool_multiplier: int = 2):
        self.token = token
        self.server = server
        self.max_workers = max_workers or min(32, (os.cpu_count() or 1) * 2)
        self.batch_size = batch_size
        self.generate_graphs = generate_graphs
        # Pool sizing derived from worker count
        pool_size = max(1, int(self.max_workers * (pool_multiplier or 1)))
        self.api_client = APIClient(server=server, max_retries=retry_count, backoff_factor=retry_delay,
                                    pool_connections=pool_size,
                                    pool_maxsize=pool_size,
                                    timeout=timeout_seconds,
                                    ssl_verify=conf.ssl_verify)

        self.timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.output_prefix = output_prefix or "run"
        base_dir = os.path.abspath(os.path.join(os.path.dirname(os.path.dirname(__file__)), '..'))
        self.output_base = os.path.join(base_dir, 'output')
        self.output_dir = os.path.join(self.output_base, f"{self.output_prefix}_{self.timestamp}")
        os.makedirs(self.output_dir, exist_ok=True)

        self.metrics = Metrics()
        self.stats = {
            'uin_stats': {'found': 0, 'not_found': 0, 'total': 0},
            'vid_stats': {'found': 0, 'not_found': 0, 'total': 0}
        }
        self.stats_lock = Lock()
        self.writer = OutputWriter(self.output_dir, chunk_size=chunk_size)

        # Runtime controls
        self.progress_interval_seconds = progress_interval_seconds
        self.gc_interval_seconds = gc_interval_seconds

    def _get_uin(self, rid: str) -> Optional[str]:
        with self.stats_lock:
            self.stats['uin_stats']['total'] += 1
        uin = self.api_client.get_uin(self.token, rid)
        with self.stats_lock:
            if uin:
                self.stats['uin_stats']['found'] += 1
            else:
                self.stats['uin_stats']['not_found'] += 1
        return uin

    def _get_vid(self, uin: str) -> Optional[str]:
        with self.stats_lock:
            self.stats['vid_stats']['total'] += 1
        vid = self.api_client.get_vid(self.token, uin)
        with self.stats_lock:
            if vid:
                self.stats['vid_stats']['found'] += 1
            else:
                self.stats['vid_stats']['not_found'] += 1
        return vid

    def process_single_request(self, rid: str, request_types: List[str]) -> Dict:
        start_time = time.time()
        result = {'rid': rid, 'status': 'processing', 'requests': {}, 'processing_time': 0}
        try:
            uin = self._get_uin(rid)
            if not uin:
                error_msg = "UIN not found for RID"
                result['status'] = 'failed'
                result['error'] = error_msg
                for rt in request_types:
                    self.metrics.update(rt, False, error_msg)
                return result

            vid = None
            if any(rt in ('auth_vid', 'print') for rt in request_types):
                vid = self._get_vid(uin)
                if not vid and any(rt != 'auth_uin' for rt in request_types):
                    error_msg = "VID not found for UIN"
                    result['status'] = 'failed'
                    result['error'] = error_msg
                    for rt in request_types:
                        if rt != 'auth_uin':
                            self.metrics.update(rt, False, error_msg)
                    return result

            success = False
            for req_type in request_types:
                if req_type == 'auth_uin':
                    token_id = self.api_client.generate_token(self.token, uin, conf.auth_partner_id)
                    if token_id:
                        cred_request = prepare_auth_request(uin, token_id, 'UIN')
                        request_id = self.api_client.create_credential_request(self.token, cred_request)
                        if request_id:
                            success = True
                            self.metrics.update(req_type, True)
                            result['requests'][req_type] = {'status': 'created', 'request_id': request_id}
                        else:
                            error_msg = "Failed to create credential request"
                            self.metrics.update(req_type, False, error_msg)
                            result['requests'][req_type] = {'status': 'failed', 'error': error_msg}
                    else:
                        error_msg = "Failed to generate token"
                        self.metrics.update(req_type, False, error_msg)
                        result['requests'][req_type] = {'status': 'token_failed', 'error': error_msg}

                elif req_type == 'auth_vid':
                    if vid:
                        uin_for_salt = self.api_client.get_uin_by_vid(self.token, vid)
                        if not uin_for_salt:
                            error_msg = "Failed to get UIN for VID"
                            self.metrics.update(req_type, False, error_msg)
                            result['requests'][req_type] = {'status': 'failed', 'error': error_msg}
                        else:
                            token_id = self.api_client.generate_token(self.token, uin_for_salt, conf.auth_partner_id)
                            if token_id:
                                cred_request = prepare_auth_request(vid, token_id, 'VID', uin_for_salt)
                                request_id = self.api_client.create_credential_request(self.token, cred_request)
                                if request_id:
                                    success = True
                                    self.metrics.update(req_type, True)
                                    result['requests'][req_type] = {'status': 'created', 'request_id': request_id}
                                else:
                                    error_msg = "Failed to create credential request"
                                    self.metrics.update(req_type, False, error_msg)
                                    result['requests'][req_type] = {'status': 'failed', 'error': error_msg}
                            else:
                                error_msg = "Failed to generate token"
                                self.metrics.update(req_type, False, error_msg)
                                result['requests'][req_type] = {'status': 'token_failed', 'error': error_msg}
                    else:
                        error_msg = "VID not available"
                        self.metrics.update(req_type, False, error_msg)
                        result['requests'][req_type] = {'status': 'failed', 'error': error_msg}

                elif req_type == 'print':
                    if vid:
                        cred_request = prepare_print_request(rid, vid)
                        request_id = self.api_client.create_credential_request(self.token, cred_request)
                        if request_id:
                            success = True
                            self.metrics.update(req_type, True)
                            result['requests'][req_type] = {'status': 'created', 'request_id': request_id}
                        else:
                            error_msg = "Failed to create credential request"
                            self.metrics.update(req_type, False, error_msg)
                            result['requests'][req_type] = {'status': 'failed', 'error': error_msg}
                    else:
                        error_msg = "VID not available"
                        self.metrics.update(req_type, False, error_msg)
                        result['requests'][req_type] = {'status': 'failed', 'error': error_msg}

            result['status'] = 'success' if success else 'failed'
        finally:
            result['processing_time'] = time.time() - start_time
        return result

    def process_requests(self, rids: List[str], request_types: List[str]) -> Dict:
        start_time = time.time()
        total_rids = len(rids)
        processed_count = 0
        success_count = 0
        error_count = 0
        last_progress_time = time.time()
        progress_interval = self.progress_interval_seconds
        last_gc_time = start_time
        total_batches = (total_rids + self.batch_size - 1) // self.batch_size

        request_type_metrics = {rt: {'total': 0, 'success': 0, 'failed': 0, 'errors': {}} for rt in request_types}

        print(f"\nTotal records: {total_rids:,}")
        print(f"Batch size: {self.batch_size:,}")
        print(f"Worker threads: {self.max_workers}")
        # Optional: show pool sizing for transparency
        # print(f"HTTP pool size: {pool_size}")
        print("Processing started...\n")

        for batch_num, i in enumerate(range(0, total_rids, self.batch_size), 1):
            batch_start = time.time()
            batch_rids = rids[i:i + self.batch_size]
            batch_results: List[Dict] = []
            batch_success = 0
            batch_errors = 0

            with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
                futures = {executor.submit(self.process_single_request, rid, request_types): rid for rid in batch_rids}
                for future in as_completed(futures):
                    result = future.result()
                    if result:
                        rid = futures[future]
                        processed_count += 1
                        if result['status'] == 'success':
                            batch_success += 1
                            success_count += 1
                        elif result['status'] in ['failed', 'error']:
                            batch_errors += 1
                            error_count += 1

                        for rt in request_types:
                            req_result = result.get('requests', {}).get(rt, {})
                            m = request_type_metrics[rt]
                            m['total'] += 1
                            if req_result.get('status') == 'created':
                                m['success'] += 1
                            else:
                                m['failed'] += 1
                                err = req_result.get('error', 'UNKNOWN_ERROR')
                                m['errors'][err] = m['errors'].get(err, 0) + 1

                        batch_results.append(result)

                        current_time = time.time()
                        if current_time - last_progress_time >= progress_interval:
                            progress = (processed_count / total_rids) * 100
                            elapsed = current_time - start_time
                            rate = processed_count / elapsed if elapsed > 0 else 0
                            eta = ((total_rids - processed_count) / rate) if rate > 0 else 0
                            print(f"\rProgress: {progress:.1f}% | Processed: {processed_count:,}/{total_rids:,} | Success: {success_count:,} | Errors: {error_count:,} | Rate: {rate:.1f}/sec | ETA: {eta/60:.1f}min", end='')
                            last_progress_time = current_time

            batch_time = time.time() - batch_start
            batch_rate = len(batch_rids) / batch_time if batch_time > 0 else 0
            print(f"\nBatch {batch_num}/{total_batches}: Processed {len(batch_rids):,} in {batch_time:.1f}s | Rate: {batch_rate:.1f}/sec | Success: {batch_success:,} | Errors: {batch_errors:,}")

            self.writer.write_batch(batch_results, batch_num)

            now = time.time()
            if (now - last_gc_time) >= self.gc_interval_seconds:
                gc.collect()
                memory_info = get_memory_usage()
                print(f"Memory usage: {memory_info['rss']:.2f}GB")
                last_gc_time = now

        total_time = time.time() - start_time
        final_metrics = {
            'total_statistics': {
                'total_records': total_rids,
                'processed_records': processed_count,
                'successful_records': success_count,
                'failed_records': error_count,
                'total_time': total_time,
                'records_per_second': processed_count / total_time if total_time > 0 else 0
            },
            'request_metrics': {},
            'worker_count': self.max_workers,
            'batch_size': self.batch_size,
            'uin_stats': self.stats['uin_stats'],
            'vid_stats': self.stats['vid_stats'],
            'api_statistics': self.api_client.get_statistics() if hasattr(self, 'api_client') else {}
        }
        for rt, m in request_type_metrics.items():
            final_metrics['request_metrics'][rt] = {
                'total': m['total'],
                'success': m['success'],
                'failed': m['failed'],
                'success_rate': (m['success'] / m['total'] * 100) if m['total'] > 0 else 0,
                'error_distribution': dict(m['errors'])
            }

        metrics_file = os.path.join(self.output_dir, 'processing_metrics.json')
        with open(metrics_file, 'w') as f:
            import json
            json.dump(final_metrics, f, indent=2)

        return {
            'status': 'completed',
            'metrics': final_metrics,
            'output_files': self.writer.output_files,
            'output_dir': self.output_dir,
            'metrics_file': metrics_file,
            'generate_report': self.generate_graphs
        }

