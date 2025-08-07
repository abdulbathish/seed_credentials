class ProcessorError(Exception):
    """Base exception for processor errors"""
    pass


class ConfigurationError(ProcessorError):
    """Raised when there's a configuration error"""
    pass


class ResourceError(ProcessorError):
    """Raised when there's a resource allocation error"""
    pass


class ProcessingError(ProcessorError):
    """Raised when there's an error during processing"""
    pass


class APIError(ProcessorError):
    """Raised when there's an error in API calls"""
    pass


class ValidationError(ProcessorError):
    """Raised when there's a validation error"""
    pass


class DataError(ProcessorError):
    """Raised when there's an error with the input data"""
    pass

