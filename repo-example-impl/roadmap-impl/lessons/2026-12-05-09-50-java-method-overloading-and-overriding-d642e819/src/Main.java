public class Main {
    // ---------- Overloading examples ----------
    public static String greet() {
        return "Hello!";
    }

    public static String greet(String name) {
        return "Hello, " + name + "!";
    }

    public static String greet(String name, int age) {
        return "Hello, " + name + ", you are " + age + " years old.";
    }

    // ---------- Overriding examples ----------
    static class Animal {
        public String sound() {
            return "Generic animal sound.";
        }
    }

    static class Dog extends Animal {
        @Override
        public String sound() {
            return "Woof! (dog sound)";
        }
    }

    // Demonstration entry point
    public static void main(String[] args) {
        System.out.println(greet());
        System.out.println(greet("Alice"));
        System.out.println(greet("Alice", 30));

        Animal generic = new Animal();
        Animal pet = new Dog(); // runtime type is Dog
        System.out.println(generic.sound());
        System.out.println(pet.sound());
    }
}
