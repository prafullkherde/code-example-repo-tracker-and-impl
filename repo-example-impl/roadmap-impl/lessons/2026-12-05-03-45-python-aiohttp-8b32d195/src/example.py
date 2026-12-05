import asyncio

FAKE_LATENCY = 0.1  # seconds, simulates network round‑trip time


class FakeHttpClient:
    """A minimal stand‑in for an asynchronous HTTP client.

    It pretends to fetch a URL by awaiting ``asyncio.sleep`` and then
    returning a deterministic HTML string. This keeps the lesson safe
    and fully runnable without external network access.
    """

    async def fetch(self, url: str) -> str:
        """Simulate an HTTP GET request.

        Args:
            url: The URL to "fetch".

        Returns:
            A fake HTML page as a string.
        """
        # Simulate network latency
        await asyncio.sleep(FAKE_LATENCY)
        # Return a deterministic response so tests can rely on it
        return f"<html>Fake page for {url}</html>"


async def main() -> None:
    client = FakeHttpClient()
    url = "https://example.com"
    print(f"Fetching {url} ...")
    response = await client.fetch(url)
    print(f"Response from {url}: {response}")


if __name__ == "__main__":
    asyncio.run(main())
