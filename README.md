# Credential Request Processor

Process credential requests (auth UIN/VID and print) with parallel I/O, retries, and structured outputs.

## System Requirements

- Python 3.8 or higher
- Minimum 8GB RAM recommended
- Multi-core CPU recommended for parallel processing
- Windows operating system (for .bat scripts) or macOS/Linux

## Features

- Multi-type credential processing (auth_uin, auth_vid, print)
- Parallel request processing
- Memory-efficient batch processing
- Automatic garbage collection
- Progress monitoring and detailed metrics
- Config-driven retries and timeouts
- Error handling and retry mechanisms

## Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd seed_credentials
```

2. Run the setup script:
```bash
# macOS/Linux
./setup_UNIX.sh

# Windows
setup_Windows.bat
```

## Configuration

### Environment Variables (.env)

```ini
# Server Configuration
server_url=<your-server-url>

# Regproc (Client Credentials)
regproc_client_id=<client-id>
regproc_secret_key=<secret-key>
regproc_app_id=<app-id>

# Application Settings
ssl_verify=true        # y/yes/true/1 to enable, n/no/false/0 to disable
# debug=false           # optional

# Credential Settings
auth_credential_type=auth
auth_partner_id=<partner-id>
auth_recepiant=<recipient>
auth_user=<service-account>
print_credential_type=print
print_partner_id=<partner-id>
```

An up-to-date minimal template is generated as `.env.example` by the setup scripts.

### Processing Configuration (config.yaml)

```yaml
processing:
  batch_size: 1000          # RIDs per batch loop
  chunk_size: 1000          # Target records per output chunk (plumbed; currently per-batch file)
  max_workers: 25           # Worker threads per batch
  memory_limit_gb: 8        # Memory threshold for warnings
  retry_count: 3            # Max HTTP retries per call
  retry_delay: 0.1          # Retry backoff factor (seconds)
  timeout_seconds: 30       # Per-request timeout
  progress_interval: 2      # Seconds between progress prints
  gc_interval: 60           # Seconds between GC/memory logs
  pool_multiplier: 2        # HTTP pool size = max_workers * pool_multiplier
```

CLI flags take precedence over YAML for supported options.

### Usage

#### Basic Usage
```bash
# Scripts
./scripts/run_auth_uin.sh
./scripts/run_vid_type.sh

# Manual
python main.py --types auth_uin --optimize --memory 8 --workers 25
```

#### Command Line Arguments
- `--types`: Request types to process (auth_uin/auth_vid/print)
- `--batch-size`: Number of requests per batch
- `--workers`: Number of parallel threads
- `--memory`: Maximum memory usage in GB
- `--optimize`: Enable automatic resource optimization
- `--detailed-report`: Generate detailed metrics

## Output Structure

```
output/
└── <timestamp>/
    ├── results_batch_*.json    # Batch results (per batch)
    └── processing_metrics.json # Aggregated metrics
```

## Performance Optimization

The processor includes several optimizations for handling large datasets:
- Batch processing with configurable size
- Memory usage monitoring
- Automatic garbage collection
- Parallel request processing
- Chunked file output

## Error Handling

The system provides comprehensive error handling:
- Request-level error tracking
- Batch retry mechanisms
- Detailed error logging
- Error aggregation in metrics

## Monitoring & Metrics

- Real-time progress updates
- Memory usage monitoring
- Success/failure rates per request type
- Processing time statistics
- Batch performance metrics

## Troubleshooting

Common issues and solutions:
1. Memory Usage
   - Adjust batch size with `--batch-size`
   - Set memory limit with `--memory`
   - Monitor memory usage in logs

2. Performance
   - Adjust worker count with `--workers`
   - Enable optimization with `--optimize`
   - Check batch processing times in logs

3. Error Handling
   - Check error logs for details
   - Verify credential settings in .env
   - Ensure proper server connectivity