import os
import time
import json
import logging
from datetime import datetime
from typing import Optional, Dict, Any, List
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from urllib3.exceptions import InsecureRequestWarning
from concurrent.futures import ThreadPoolExecutor, as_completed
from threading import Lock

# Suppress insecure request warnings
requests.packages.urllib3.disable_warnings(InsecureRequestWarning)

class APIClient:
    """
    Optimized API client for MOSIP credential requests with connection pooling,
    retry logic, and performance optimizations.
    """
    
    def __init__(
        self,
        server: str,
        max_retries: int = 3,
        backoff_factor: float = 0.1,
        pool_connections: int = 100,
        pool_maxsize: int = 100,
        timeout: int = 30,
        ssl_verify: bool = False
    ):
        """
        Initialize API client with optimized connection settings.
        
        Args:
            server: Base server URL
            max_retries: Maximum number of retry attempts
            pool_connections: Number of connection pools
            pool_maxsize: Maximum size of each connection pool
            timeout: Request timeout in seconds
            ssl_verify: Whether to verify SSL certificates
        """
        self.server = server.rstrip('/')
        self.timeout = timeout
        self.ssl_verify = ssl_verify
        self.session = self._create_session(max_retries, backoff_factor, pool_connections, pool_maxsize)
        self.lock = Lock()
        self.stats = {
            'requests': 0,
            'successes': 0,
            'failures': 0,
            'retries': 0,
            'timing': []
        }
        
    def _create_session(self, max_retries: int, backoff_factor: float, pool_connections: int, pool_maxsize: int) -> requests.Session:
        """Create session with connection pooling and retry strategy"""
        session = requests.Session()
        
        # Configure retry strategy
        retry_strategy = Retry(
            total=max_retries,
            backoff_factor=backoff_factor,  # Configurable backoff
            status_forcelist=[408, 429, 500, 502, 503, 504],
            allowed_methods=["GET", "POST"]
        )
        
        # Configure connection pooling
        adapter = HTTPAdapter(
            pool_connections=pool_connections,
            pool_maxsize=pool_maxsize,
            max_retries=retry_strategy,
            pool_block=False
        )
        
        session.mount('http://', adapter)
        session.mount('https://', adapter)
        return session
    
    def _make_request(self, method: str, endpoint: str, token: str, 
                 params: Dict = None, json_data: Dict = None) -> Optional[Dict]:
        """Make HTTP request with error handling and statistics tracking."""
        url = f"{self.server}/{endpoint.lstrip('/')}"
        start_time = time.time()
        
        try:
            response = self.session.request(
                method=method,
                url=url,
                params=params,
                json=json_data,
                cookies={'Authorization': token},
                verify=self.ssl_verify,
                timeout=self.timeout
            )
            
            # Parse response first to get error messages if any
            response_data = response.json()
            if response.status_code != 200:
                error_data = response_data.get('errors', [{}])[0]
                error_message = error_data.get('message', 'Unknown API error')
                raise Exception(error_message)
            
            with self.lock:
                self.stats['requests'] += 1
                self.stats['successes'] += 1
                self.stats['timing'].append(time.time() - start_time)
            
            return response_data.get('response')
            
        except requests.exceptions.RequestException as e:
            with self.lock:
                self.stats['requests'] += 1
                self.stats['failures'] += 1
            
            if hasattr(e, 'response') and e.response is not None:
                try:
                    error_data = e.response.json()
                    error_message = error_data.get('errors', [{}])[0].get('message', str(e))
                except:
                    error_message = e.response.text or str(e)
            else:
                error_message = str(e)
                
            raise Exception(error_message)
            
    def get_uin(self, token: str, rid: str) -> Optional[str]:
        """Get UIN by RID"""
        try:
            endpoint = f"idrepository/v1/identity/idvid/{rid}"
            response = self._make_request('GET', endpoint, token)
            return response.get('identity', {}).get('UIN') if response else None
        except Exception as e:
            logging.error(f"Failed to get UIN for RID {rid}: {str(e)}")
            return None
    
    def get_vid(self, token: str, uin: str) -> Optional[str]:
        """Get perpetual VID by UIN"""
        try:
            endpoint = f"idrepository/v1/vid/uin/{uin}"
            response = self._make_request('GET', endpoint, token)
            
            if response:
                perpetual_vids = [
                    vid["vid"] for vid in response 
                    if vid.get("vidType") == "PERPETUAL"
                ]
                return perpetual_vids[0] if perpetual_vids else None
            return None
            
        except Exception as e:
            logging.error(f"Failed to get VID for UIN {uin}: {str(e)}")
            return None
    
    def get_uin_by_vid(self, token: str, vid: str) -> Optional[str]:
        """Get UIN by VID (same endpoint as RID/VID identity lookup)."""
        try:
            endpoint = f"idrepository/v1/identity/idvid/{vid}"
            response = self._make_request('GET', endpoint, token)
            return response.get('identity', {}).get('UIN') if response else None
        except Exception as e:
            logging.error(f"Failed to get UIN for VID {vid}: {str(e)}")
            return None

    def generate_token(self, token: str, id_value: str, partner_code: str) -> Optional[str]:
        """Generate token ID"""
        try:
            # Align with server endpoint used elsewhere in the codebase
            endpoint = f"v1/keymanager/tokenid/{id_value}/{partner_code}"
            response = self._make_request('GET', endpoint, token)
            return response.get('tokenID') if response else None
        except Exception as e:
            logging.error(f"Failed to generate token: {str(e)}")
            return None
    
    def create_credential_request(self, token: str, request: Dict) -> Optional[str]:
        """Create credential request"""
        try:
            endpoint = "v1/credentialrequest/requestgenerator"
            payload = {
                "id": "mosip.credentialrequest",
                "request": request,
                "requesttime": datetime.now().strftime('%Y-%m-%dT%H:%M:%S.%f')[:-3] + 'Z',
                "version": "1.0"
            }
            
            response = self._make_request('POST', endpoint, token, json_data=payload)
            return response.get('requestId') if response else None
        except Exception as e:
            logging.error(f"Failed to create credential request: {str(e)}")
            return None
    
    def batch_process(self, token: str, requests: List[Dict], 
                     max_workers: int = 10) -> List[Dict]:
        """
        Process multiple requests in parallel.
        
        Args:
            token: Authentication token
            requests: List of request parameters
            max_workers: Maximum number of parallel workers
            
        Returns:
            List of processed results
        """
        results = []
        
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = []
            for req in requests:
                if req.get('type') == 'uin':
                    futures.append(executor.submit(self.get_uin, token, req['rid']))
                elif req.get('type') == 'vid':
                    futures.append(executor.submit(self.get_vid, token, req['uin']))
                elif req.get('type') == 'token':
                    futures.append(executor.submit(
                        self.generate_token, token, req['id'], req['partner']))
                elif req.get('type') == 'credential':
                    futures.append(executor.submit(
                        self.create_credential_request, token, req['data']))
            
            for future in as_completed(futures):
                try:
                    result = future.result(timeout=self.timeout)
                    results.append(result)
                except Exception as e:
                    results.append({'error': str(e)})
        
        return results
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get request statistics"""
        with self.lock:
            stats = self.stats.copy()
            avg_time = sum(stats['timing']) / len(stats['timing']) if stats['timing'] else 0
            
            return {
                'total_requests': stats['requests'],
                'successful_requests': stats['successes'],
                'failed_requests': stats['failures'],
                'success_rate': (stats['successes'] / stats['requests'] * 100) 
                            if stats['requests'] > 0 else 0,
                'average_response_time': avg_time,
                'retries': stats['retries']
            }
    
    def close(self):
        """Close the session and cleanup"""
        if self.session:
            self.session.close()

