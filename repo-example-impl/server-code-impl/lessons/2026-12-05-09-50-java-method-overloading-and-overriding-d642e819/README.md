# Method Overloading and Overriding

## Learning aim
Teach beginners the difference between method **overloading** (same name, different parameter lists) and **overriding** (subclass provides its own implementation of a superclass method). The lesson includes a tiny runnable program and deterministic tests.

## Fundamentals
* **Overloading** – multiple methods with the same name in one class, each with a distinct parameter list.
* **Overriding** – a subclass defines a method with exactly the same signature as one in its superclass, replacing the superclass behaviour.
* The compiler chooses the correct overloaded method at *compile‑time*; the JVM selects the overridden method at *run‑time* based on the actual object type.

## How the code works
The `Main` class defines three overloaded `greet` methods. A superclass `Animal` declares a `sound()` method. The subclass `Dog` overrides `sound()` to return a dog‑specific sound. The `main` method demonstrates both concepts and prints the results.

## Requirements
* Java 21 (or any Java 8+ compatible JDK)
* No external libraries – only `java.lang` and `java.util`

## Run the example
```bash
javac -d build src/Main.java
java -cp build Main
```
Expected console output:
```
Hello!
Hello, Alice!
Hello, Alice, you are 30 years old.
Generic animal sound.
Woof! (dog sound)
```

## Run the tests
```bash
javac -d build src/Main.java tests/ExampleTest.java
java -ea -cp build ExampleTest
```
If everything is correct you will see:
```
All tests passed!
```

## Expected result
The program prints the overloaded greetings, then the generic animal sound followed by the dog’s overridden sound. The test suite checks each method returns the exact string shown above.

## Try changing it
* Add another overload of `greet` that takes a `String...` varargs and observe how the compiler resolves calls.
* Create another subclass of `Animal` (e.g., `Cat`) and override `sound()`.
* Remove the `@Override` annotation from `Dog.sound()` – the program still works, but the annotation helps catch mistakes.

---
**Compilation & execution commands**
```
# Compile both source and test files
javac -d build src/Main.java tests/ExampleTest.java
# Run the demonstration program
java -cp build Main
# Run the tests (assertions enabled)
java -ea -cp build ExampleTest
```

## Live source references
- Developer-roadmap topic: [selected topic](https://raw.githubusercontent.com/nilbuild/developer-roadmap/master/roadmaps/java/content/method-overloading--overriding@y-i56f1P_mMdvyBr7J4XE.md)
- This is original teaching code informed by the linked syllabus, not a copy of upstream implementation code.
