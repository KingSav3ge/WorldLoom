import asyncio

import pytest

from rate_limit import consume_rate_limit


class FakeCollection:
    def __init__(self):
        self.records = {}
        self.calls = []

    async def find_one_and_update(self, query, update, *, upsert, return_document):
        self.calls.append((query, update, upsert, return_document))
        key = query["_id"]
        if key not in self.records:
            if not upsert:
                return None
            self.records[key] = {"_id": key, "count": 0}
            self.records[key].update(update.get("$setOnInsert", {}))
        self.records[key]["count"] += update["$inc"]["count"]
        return dict(self.records[key])


def test_allows_limit_then_rejects_until_fixed_window_resets():
    async def run():
        collection = FakeCollection()
        results = [
            await consume_rate_limit(collection, "203.0.113.4", "press-contact", 2, 900, now=100.0)
            for _ in range(3)
        ]
        assert [allowed for allowed, _ in results] == [True, True, False]
        assert all(retry == 800 for _, retry in results)
        assert len(collection.records) == 1
    asyncio.run(run())


def test_window_reset_starts_a_new_bucket():
    async def run():
        collection = FakeCollection()
        first = await consume_rate_limit(collection, "203.0.113.4", "press-contact", 1, 60, now=59.0)
        second = await consume_rate_limit(collection, "203.0.113.4", "press-contact", 1, 60, now=60.0)
        assert first == (True, 1)
        assert second == (True, 60)
        assert len(collection.records) == 2
    asyncio.run(run())


def test_identity_is_not_stored_and_scopes_are_independent():
    async def run():
        collection = FakeCollection()
        await consume_rate_limit(collection, "198.51.100.7", "waitlist", 1, 900, now=100.0)
        await consume_rate_limit(collection, "198.51.100.7", "press-contact", 1, 900, now=100.0)
        serialized = repr(collection.records)
        assert "198.51.100.7" not in serialized
        assert "waitlist" in serialized
        assert "press-contact" in serialized
        assert len(collection.records) == 2
    asyncio.run(run())


def test_rejects_invalid_configuration():
    async def run():
        collection = FakeCollection()
        with pytest.raises(ValueError):
            await consume_rate_limit(collection, "", "waitlist", 1, 60, now=1.0)
        with pytest.raises(ValueError):
            await consume_rate_limit(collection, "127.0.0.1", "waitlist", 0, 60, now=1.0)
        with pytest.raises(ValueError):
            await consume_rate_limit(collection, "127.0.0.1", "waitlist", 1, 0, now=1.0)
        assert collection.calls == []
    asyncio.run(run())
