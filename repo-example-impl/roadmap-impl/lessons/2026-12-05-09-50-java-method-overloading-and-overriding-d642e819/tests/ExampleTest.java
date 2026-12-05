public class ExampleTest {
    public static void main(String[] args) {
        // Test overloads
        assert Main.greet().equals("Hello!") : "greet() failed";
        assert Main.greet("Alice").equals("Hello, Alice!") : "greet(String) failed";
        assert Main.greet("Alice", 30).equals("Hello, Alice, you are 30 years old.") : "greet(String,int) failed";

        // Test overriding
        Main.Animal generic = new Main.Animal();
        Main.Animal dog = new Main.Dog(); // actual object is Dog
        assert generic.sound().equals("Generic animal sound.") : "Animal.sound() failed";
        assert dog.sound().equals("Woof! (dog sound)") : "Dog.sound() overriding failed";

        System.out.println("All tests passed!");
    }
}
