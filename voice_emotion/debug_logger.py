import os
from datetime import datetime

LOG_FILE = os.path.join(os.path.dirname(__file__), 'debug_errors.log')

def log_error(error_msg, traceback_msg=None):
    with open(LOG_FILE, 'a', encoding='utf-8') as f:
        f.write(f"--- {datetime.now()} ---\n")
        f.write(f"Error: {error_msg}\n")
        if traceback_msg:
            f.write(f"Traceback:\n{traceback_msg}\n")
        f.write("-" * 30 + "\n\n")
