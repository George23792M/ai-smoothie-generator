import logging
import re
import warnings


BLOCKED_LOG_PHRASES = [
    "PydanticSerializationUnexpectedValue",
    "LangChainPendingDeprecationWarning"
]

# Compile a regex pattern to match any of the blocked phrases for efficient filtering
BLOCKED_REGEX = re.compile("|".join(map(re.escape, BLOCKED_LOG_PHRASES)))

class LogFilter(logging.Filter):
    """Custom logging filter to block specific log messages based on defined phrases."""
    
    def filter(self, record: logging.LogRecord) -> bool:
        # Check if the log message contains any of the blocked phrases
        if BLOCKED_REGEX.search(record.getMessage()):
            return False  # Block this log message
        return True  # Allow this log message
    
def setup_logging_filters():
    """Configure logging to use the custom filter."""
    
    logging.captureWarnings(True)  # Capture warnings as log messages
    
    logging.getLogger().addFilter(LogFilter())
    
    logging.getLogger("py.warnings").addFilter(LogFilter())  