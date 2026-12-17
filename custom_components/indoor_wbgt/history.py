"""Per-room display reference for a gap in reporting."""
from datetime import timedelta


class LastValid:
    def __init__(self):
        self._reference = None

    def update(self, result, now, temperature_age, humidity_age):
        if result.status == "stale":
            return self._reference

        # Other invalid states end the previous run of valid readings.
        self._reference = None
        if result.status == "valid":
            self._reference = {
                "last_valid_wbgt": result.wbgt,
                "last_valid_temperature_reported": (
                    now - timedelta(seconds=temperature_age)
                ).isoformat(),
                "last_valid_humidity_reported": (
                    now - timedelta(seconds=humidity_age)
                ).isoformat(),
            }
        return None
