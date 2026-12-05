import unittest
import asyncio
from src.example import FakeHttpClient, FAKE_LATENCY

class TestFakeHttpClient(unittest.IsolatedAsyncioTestCase):
    async def test_fetch_returns_expected_html(self):
        client = FakeHttpClient()
        url = "https://test.com"
        expected = f"<html>Fake page for {url}</html>"
        result = await client.fetch(url)
        self.assertEqual(result, expected)

    async def test_latency_is_approximately_FAKE_LATENCY(self):
        client = FakeHttpClient()
        url = "https://test.com"
        start = asyncio.get_event_loop().time()
        await client.fetch(url)
        elapsed = asyncio.get_event_loop().time() - start
        # Allow a small tolerance because of scheduler overhead
        self.assertAlmostEqual(elapsed, FAKE_LATENCY, delta=0.02)

if __name__ == "__main__":
    unittest.main()
