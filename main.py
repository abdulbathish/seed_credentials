import argparse
import sys
import os
from typing import List, Optional, Dict
from datetime import datetime
import psutil
from dotenv import load_dotenv
import pandas as pd
import gc

from src.utils.app_path import env_path, log_path, source_path
from src.utils.config_manager import ConfigManager
from src.utils.app_logger import init_logger, info, error, debug, warning
from src.utils.app_session import MosipSession
from src.utils.app_helper import get_memory_usage, format_memory_info

from src.processor.config import ProcessorConfig
from src.processor import Processor
from src.processor.exceptions import ConfigurationError, DataError
import urllib3

load_dotenv(dotenv_path=env_path)
from src import config as conf

# Disable SSL warnings
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

class InputValidator:
    """Validates and processes input data"""
    
    @staticmethod
    def validate_rid_format(rid: str) -> bool:
        """Validate RID format"""
        if not rid:  # Check if RID is empty
            return False
        try:
            return rid.isalnum()  # Check if RID contains only alphanumeric characters
        except Exception:
            return False
    
    @staticmethod
    def process_input_file(file_path: str, chunk_size: int = 10000) -> List[str]:
        """Process input file with validation"""
        if not os.path.exists(file_path):
            raise DataError(f"Input file not found: {file_path}")
            
        valid_rids = []
        invalid_rids = []
        total_processed = 0
        
        try:
            for chunk in pd.read_csv(file_path, chunksize=chunk_size, header=None, names=['rid']):
                total_processed += len(chunk)
                
                for rid in chunk['rid']:
                    rid_str = str(rid).strip()
                    if InputValidator.validate_rid_format(rid_str):
                        valid_rids.append(rid_str)
                    else:
                        invalid_rids.append(rid_str)
                        
                if total_processed % 100000 == 0:
                    info(f"Processed {total_processed:,} records...")
            
            if invalid_rids:
                warning_file = os.path.join('logs', 'invalid_rids.txt')
                os.makedirs(os.path.dirname(warning_file), exist_ok=True)
                with open(warning_file, 'w') as f:
                    f.write('\n'.join(invalid_rids))
                warning(f"Found {len(invalid_rids):,} invalid RIDs. See {warning_file}")
                
            if not valid_rids:
                raise DataError("No valid RIDs found in input file")
                
            info(f"Validated {len(valid_rids):,} RIDs out of {total_processed:,} total records")
            return valid_rids
            
        except Exception as e:
            raise DataError(f"Error processing input file: {str(e)}")

class ProcessingManager:
    """Manages the credential request processing workflow"""
    
    def __init__(self, args: argparse.Namespace):
        self.args = args
        self.start_time = datetime.now()
        
        os.makedirs(os.path.dirname(log_path), exist_ok=True)
        init_logger(log_path)
        
    def initialize(self) -> None:
        """Initialize processing environment"""
        self.check_system_resources()
        
        try:
            self.session = MosipSession(
                conf.server_url,
                conf.regproc_client_id,
                conf.regproc_secret_key,
                conf.regproc_app_id,
            )
        except Exception as e:
            raise ConfigurationError(f"Failed to initialize MOSIP session: {e}")
            
        # Validate request types
        if not all(rt in ['print', 'auth_vid', 'auth_uin'] for rt in self.args.types):
            raise ConfigurationError(f"Invalid request types: {self.args.types}")
    
    def check_system_resources(self) -> None:
        """Check if system meets requirements"""
        mem_info = get_memory_usage()
        memory_threshold = self.args.memory or 8.0
        
        if mem_info['rss'] > memory_threshold * 0.9:  # 90% of threshold
            warning(f"High memory usage detected: {format_memory_info(mem_info)}")
        
        cpu_percent = psutil.cpu_percent(interval=1)
        if cpu_percent > 90:
            warning(f"High CPU usage detected: {cpu_percent}%")
    
    def process(self) -> None:
        """Main processing workflow"""
        try:
            self.initialize()
            
            info("Validating input file...")
            source_list = InputValidator.process_input_file(source_path)
            
            # Load optional YAML config and merge with CLI
            cfg = ConfigManager("config.yaml").get_all()
            cfg_processing = cfg.get('processing', {}) if cfg else {}

            config = ProcessorConfig(
                batch_size=self.args.batch_size or cfg_processing.get('batch_size', 1000),
                max_workers=self.args.workers or cfg_processing.get('max_workers'),
                memory_threshold_gb=self.args.memory or cfg_processing.get('memory_limit_gb', 8.0),
                chunk_size=self.args.chunk_size or cfg_processing.get('chunk_size', 1000),
                retry_count=cfg_processing.get('retry_count', 3),
                retry_delay=cfg_processing.get('retry_delay', 0.1),
                timeout_seconds=cfg_processing.get('timeout_seconds', 30),
                progress_interval=cfg_processing.get('progress_interval', 2),
                gc_interval=cfg_processing.get('gc_interval', 60),
                pool_multiplier=cfg_processing.get('pool_multiplier', 2)
            )
            
            config_valid = config.validate()
            if not config_valid['valid']:
                raise ConfigurationError(f"Invalid configuration: {', '.join(config_valid['issues'])}")
            
            processor = Processor(
                token=self.session.token,
                server=conf.server_url,
                max_workers=config.max_workers,
                batch_size=config.batch_size,
                generate_graphs=self.args.detailed_report,
                output_prefix=self.args.output_prefix,
                retry_count=config.retry_count,
                retry_delay=config.retry_delay,
                timeout_seconds=config.timeout_seconds,
                chunk_size=config.chunk_size,
                progress_interval_seconds=config.progress_interval,
                gc_interval_seconds=config.gc_interval,
                pool_multiplier=config.pool_multiplier
            )
            
            results = processor.process_requests(
                rids=source_list,
                request_types=self.args.types
            )
            
            # Generate report if requested
            if self.args.detailed_report and results.get('generate_report'):
                from src.report_generator import PerformanceReportGenerator
                report_gen = PerformanceReportGenerator(results['output_dir'])
                report_paths = report_gen.save_outputs(
                    metrics=results['metrics'],
                    request_types=self.args.types,
                    total_rids=len(source_list)
                )
                results['report_file'] = report_paths['report']
            
            self._generate_summary(results['metrics'])
            
            info("\nOutput Files:")
            info(f"- Results directory: {results['output_dir']}")
            if 'metrics_file' in results:
                info(f"- Metrics file: {results['metrics_file']}")
            if 'report_file' in results:
                info(f"- Detailed report: {results['report_file']}")
            
        except Exception as e:
            error(f"Processing failed: {str(e)}")
            raise
    
    def _generate_summary(self, metrics: Dict) -> None:
        """Generate processing summary"""
        end_time = datetime.now()
        total_time = (end_time - self.start_time).total_seconds()
        
        info("\nProcessing Summary:")
        info("==================")
        
        request_metrics = metrics.get('request_metrics', {})
        for req_type in self.args.types:
            stats = request_metrics.get(req_type, {})
            success_count = stats.get('success', 0)
            total_count = stats.get('total', 0)
            
            info(f"\n{req_type.upper()}:")
            if total_count > 0:
                success_rate = (success_count / total_count * 100)
                info(f"- Success rate: {success_rate:.2f}%")
                info(f"- Processed: {success_count:,}/{total_count:,}")
            else:
                info("- No requests processed")
            
            timing_stats = stats.get('timing_statistics', {})
            avg_time = timing_stats.get('processing_time', {}).get('avg', 0)
            if avg_time > 0:
                info(f"- Average processing time: {avg_time:.3f}s")
        
        info(f"\nTotal execution time: {total_time:.2f}s")
        
        mem_info = get_memory_usage()
        info(f"Final memory usage: {format_memory_info(mem_info)}")

        if 'summary' in metrics:
            info("\nProcessing Details:")
            for key, value in metrics['summary'].items():
                info(f"- {key}: {value}")

def create_arg_parser() -> argparse.ArgumentParser:
    """Create and configure argument parser"""
    parser = argparse.ArgumentParser(
        description='Enhanced Credential Request Processor',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  Standard processing:
    %(prog)s --types print auth_vid --batch-size 1000
    %(prog)s --types print --workers 25 --memory 8
    
  Performance optimized:
    %(prog)s --types print --optimize
    %(prog)s --types print auth_vid --optimize --memory 16
        """
    )
    
    parser.add_argument('--types', nargs='+', 
                      choices=['print', 'auth_vid', 'auth_uin'],
                      required=True,
                      help='Request types to process')
    
    # Processing options
    process_group = parser.add_argument_group('Processing options')
    process_group.add_argument('--batch-size', type=int,
                          help='Number of requests per batch')
    process_group.add_argument('--chunk-size', type=int,
                          help='Number of records per output file')
    process_group.add_argument('--workers', type=int,
                          help='Number of processing threads')
    
    # Resource options
    resource_group = parser.add_argument_group('Resource options')
    resource_group.add_argument('--optimize', action='store_true',
                           help='Enable automatic resource optimization')
    resource_group.add_argument('--memory', type=int,
                           help='Maximum memory usage in GB')
    resource_group.add_argument('--timeout', type=int,
                           help='Request timeout in seconds')
    
    # Output options
    output_group = parser.add_argument_group('Output options')
    output_group.add_argument('--output-prefix', type=str,
                          help='Prefix for output directory')
    output_group.add_argument('--detailed-report', action='store_true',
                          help='Generate detailed performance report')
    
    return parser

def main():
    """Main entry point"""
    args = create_arg_parser().parse_args()
    
    try:
        manager = ProcessingManager(args)
        manager.process()
    except KeyboardInterrupt:
        error("\nProcessing interrupted by user")
        sys.exit(1)
    except Exception as e:
        import traceback
        error(f"Fatal error: {str(e)}")
        error("Full traceback:")
        error(traceback.format_exc())
        sys.exit(1)

if __name__ == "__main__":
    main()