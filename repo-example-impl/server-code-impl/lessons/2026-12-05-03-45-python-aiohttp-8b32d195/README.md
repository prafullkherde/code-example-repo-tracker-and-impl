# Asynchronous HTTP‑like Calls with asyncio

## Learning aim
Teach beginners how to structure asynchronous code that mimics an HTTP request using only the Python standard library.

## Fundamentals
- `async` / `await` syntax
- `asyncio` event loop
- Writing coroutine functions
- Running coroutines with `asyncio.run`

## How the code works
`src/example.py` defines a tiny ``FakeHttpClient`` class that pretends to fetch a URL. The ``fetch`` coroutine uses ``asyncio.sleep`` to simulate network latency and then returns a deterministic response string. The module also contains a ``main`` function that runs an example request and prints the result.

## Requirements
- Python 3.12 (or any 3.7+ version)
- No external dependencies

## Run the example
```bash
python src/example.py
```
Expected output:
```
Fetching https://example.com ...
Response from https://example.com: <html>Fake page</html>
```

## Run the tests
```bash
python -m unittest discover -s tests -v
```
All tests should pass.

## Expected result
The program demonstrates how asynchronous code can be written and executed without blocking the interpreter, laying the groundwork for real HTTP libraries such as ``aiohttp``.

## Try changing it
- Modify ``FAKE_LATENCY`` to see the effect on the simulated delay.
- Change the returned HTML string to experiment with different responses.
- Replace the ``FakeHttpClient`` with a real ``aiohttp`` client when you are ready to make real network calls.

## Live source references
- Developer-roadmap topic: [selected topic](https://raw.githubusercontent.com/nilbuild/developer-roadmap/master/roadmaps/python/content/aiohttp@IBVAvFtN4mnIPbIuyUvEb.md)
- This is original teaching code informed by the linked syllabus, not a copy of upstream implementation code.
