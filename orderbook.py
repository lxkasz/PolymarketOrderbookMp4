"""L2 Orderbook for a single token."""


class Orderbook:
    def __init__(self) -> None:
        self.bids: dict[str, float] = {}
        self.asks: dict[str, float] = {}

    def replace(self, bids: list[dict], asks: list[dict]) -> None:
        """Full snapshot replace from a "book" event."""
        self.bids = {b["price"]: float(b["size"]) for b in bids}
        self.asks = {a["price"]: float(a["size"]) for a in asks}

    def apply_delta(self, price: str, size: float, side: str) -> None:
        """Apply a delta update. size == 0.0 means remove the level."""
        if side == "BUY":
            book = self.bids
        else:
            book = self.asks

        if size == 0.0:
            book.pop(price, None)
        else:
            book[price] = size

    def best_bid(self) -> float | None:
        """Return highest bid price as float, or None if empty."""
        if not self.bids:
            return None
        return max(float(p) for p in self.bids)

    def best_ask(self) -> float | None:
        """Return lowest ask price as float, or None if empty."""
        if not self.asks:
            return None
        return min(float(p) for p in self.asks)

    def top_n_bids(self, n: int) -> list[tuple[float, float] | None]:
        """Return top n bids sorted DESCENDING by price. Pad with None if fewer levels."""
        sorted_bids = sorted(self.bids.items(), key=lambda x: float(x[0]), reverse=True)
        result = [(float(p), s) for p, s in sorted_bids]
        while len(result) < n:
            result.append(None)
        return result[:n]

    def top_n_asks(self, n: int) -> list[tuple[float, float] | None]:
        """Return top n asks sorted ASCENDING by price. Pad with None if fewer levels."""
        sorted_asks = sorted(self.asks.items(), key=lambda x: float(x[0]))
        result = [(float(p), s) for p, s in sorted_asks]
        while len(result) < n:
            result.append(None)
        return result[:n]
