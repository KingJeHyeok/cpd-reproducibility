"""External receipt service for the simulated station journal."""

from dataclasses import dataclass
import math


@dataclass(frozen=True, slots=True)
class AnchorReceipt:
    records: int
    tip: str
    timestamp: float

    def matches_delivered_prefix(self, tips):
        """Verify the receipt against the supervisor's own observed prefix."""
        return tips.get(self.records) == self.tip


@dataclass(frozen=True, slots=True)
class AnchorCadence:
    records: int = 10
    minutes: float = 5

    def __post_init__(self):
        if type(self.records) is not int or self.records < 1 or not math.isfinite(self.minutes) or self.minutes < .1:
            raise ValueError("Use a positive record count and an interval of at least 0.1 minute")


class ExternalAnchor:
    """Retain every receipt outside the station journal's storage."""

    def __init__(self, cadence=AnchorCadence()):
        self.cadence = cadence
        self._receipts = []

    @property
    def receipts(self):
        return tuple(self._receipts)

    def record_tip(self, records, tip, timestamp):
        if self._receipts:
            last = self._receipts[-1]
            if timestamp < last.timestamp or records < last.records:
                raise ValueError("Anchor receipt regression")
            if records == last.records and tip == last.tip:
                return None
        receipt = AnchorReceipt(records, tip, timestamp)
        self._receipts.append(receipt)
        return receipt

    def verify(self, journal):
        """Check the chain and every committed prefix, including after truncation."""
        if not journal.verify():
            return "invalid_chain"
        if not self._receipts:
            return "unanchored"
        rows = journal.query()
        for receipt in self._receipts:
            if receipt.records > len(rows) or (receipt.records and rows[receipt.records - 1]["hash"] != receipt.tip):
                return "anchor_mismatch"
        return "verified"
