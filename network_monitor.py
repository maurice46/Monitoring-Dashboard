"""collect network statistics"""

import psutil
import time

class NetworkMonitor:
    # speeds mearued over less time than this are mostly noise 
    # one packet in a millisecond looks like huge burst, so resuse the last result instead
    MIN_INTERVAL = 0.5 # seconds

    def __init__(self):
        self.previous_stats = psutil.net_io_counters()
        self.previous_time = time.monotonic()
        self.last_result = self._build_result(0.0, 0.0)

    def get_network_stats(self):
        stats = psutil.net_io_counters()

        return {
            "bytes_sent": stats.bytes_sent,
            "bytes_received": stats.bytes_recv
        }
    
    def get_network_speed(self):
        current_time = time.monotonic()
        elapsed_time = current_time - self.previous_time

        # too soon since the last reading: return the previous speed
        # and keep the old baseline so the next reading covers a full interval
        if elapsed_time < self.MIN_INTERVAL:
            return dict(self.last_result)

        current_stats = psutil.net_io_counters()
        previous_stats = self.previous_stats

        # advance the baseline
        self.previous_stats = current_stats
        self.previous_time = current_time

        upload_delta = current_stats.bytes_sent - previous_stats.bytes_sent
        download_delta = current_stats.bytes_recv - previous_stats.bytes_recv
        upload = max(0.0, upload_delta / elapsed_time)
        download = max(0.0, download_delta / elapsed_time)

        self.last_result = self._build_result(upload, download)
        return dict(self.last_result)

    @staticmethod
    def _build_result(upload, download):
        return {
            "upload": upload,                         # bytes per second
            "download": download,                     # bytes per second
            "upload_mbps": upload * 8 / 1_000_000,    # megabits per second
            "download_mbps": download * 8 / 1_000_000
        }



