from enum import Enum
from typing import Dict, Any

class RequestType(Enum):
    """Request type enumeration"""
    PRINT = "print"
    AUTH_VID = "auth_vid"
    AUTH_UIN = "auth_uin"
    
class ProcessingStatus(Enum):
    """Processing status enumeration"""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    
class ErrorCodes:
    """Error codes and messages"""
    UIN_NOT_FOUND = "UIN_001"
    VID_NOT_FOUND = "VID_001"
    TOKEN_GENERATION_FAILED = "TOKEN_001"
    REQUEST_PROCESSING_ERROR = "PROC_001"
    VALIDATION_ERROR = "VAL_001"
    API_ERROR = "API_001"
    
    messages: Dict[str, str] = {
        UIN_NOT_FOUND: "UIN not found for given RID",
        VID_NOT_FOUND: "VID not found for given UIN",
        TOKEN_GENERATION_FAILED: "Failed to generate token",
        REQUEST_PROCESSING_ERROR: "Error processing request",
        VALIDATION_ERROR: "Validation error",
        API_ERROR: "API call failed"
    }

DEFAULT_CONFIG: Dict[str, Any] = {
    "processing": {
        "batch_size": 1000,
        "checkpoint_frequency": 10000,
        "sample_window": 10000,
        "min_workers": 4,
        "max_workers": 25,
        "memory_limit_gb": 8,
        "timeout_seconds": 300,
        "retry_count": 3,
        "retry_delay": 5
    },
    "optimization": {
        "enabled": True,
        "target_memory_usage": 0.8,
        "target_cpu_usage": 0.7
    },
    "reporting": {
        "generate_graphs": True,
        "detailed_metrics": True,
        "save_checkpoints": True
    },
    "monitoring": {
        "enabled": True,
        "metrics_port": 9090,
        "collect_system_metrics": True
    }
}