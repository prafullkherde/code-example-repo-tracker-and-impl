# Threads in Java

## Learning aim
Learn how to create and start threads in Java using both the `Runnable` interface and extending the `Thread` class, and understand basic thread synchronization.

## Fundamentals
- A thread is a lightweight sub‑process that runs concurrently with other threads.
- In Java you can create a thread by:
  1. Implementing `Runnable` and passing it to a `Thread` object.
  2. Extending the `Thread` class and overriding `run()`.
- The `start()` method begins execution; `run()` contains the thread’s work.
- Simple synchronization can be achieved with `synchronized` blocks or methods.

## How the code works
`Main.java` contains two example tasks:
1. **CounterTask** implements `Runnable` and increments a shared counter safely using a synchronized method.
2. **PrinterThread** extends `Thread` and prints numbers from 1 to 5.
The `main` method starts both threads, waits for them to finish with `join()`, and then prints the final counter value.

## Requirements
- Java 21 (or any Java 8+ version)
- No external libraries; only `java.lang` and `java.util` are used.

## Run the example
```bash
# Compile
javac -d build src/Main.java tests/ExampleTest.java

# Run the demonstration
java -cp build Main
```
You should see the numbers printed by `PrinterThread` and the final counter value.

## Run the tests
```bash
java -ea -cp build ExampleTest
```
The test will verify that the counter ends at the expected value and that the thread output contains the numbers 1‑5.

## Expected result
When running the demo:
```
PrinterThread: 1
PrinterThread: 2
PrinterThread: 3
PrinterThread: 4
PrinterThread: 5
Final counter value: 1000
```
When running the tests you should see:
```
All tests passed!
```

## Try changing it
- Modify the number of increments in `CounterTask` and observe the final counter.
- Replace the `synchronized` method with an `AtomicInteger` to see a lock‑free approach.
- Add a second `PrinterThread` and watch the interleaved output.

## Live source references
- Developer-roadmap topic: [selected topic](https://raw.githubusercontent.com/nilbuild/developer-roadmap/master/roadmaps/java/content/threads@u_YysD7Bpnq-xkFX5yJGz.md)
