public class Main {
    // shared counter
    private static int counter = 0;

    // synchronized method to safely increment the counter
    private static synchronized void increment() {
        counter++;
    }

    // Runnable implementation
    public static class CounterTask implements Runnable {
        private final int increments;
        public CounterTask(int increments) {
            this.increments = increments;
        }
        @Override
        public void run() {
            for (int i = 0; i < increments; i++) {
                increment();
            }
        }
    }

    // Thread subclass
    public static class PrinterThread extends Thread {
        @Override
        public void run() {
            for (int i = 1; i <= 5; i++) {
                System.out.println("PrinterThread: " + i);
                try {
                    Thread.sleep(10); // small pause to make output clearer
                } catch (InterruptedException e) {
                    // ignore for this demo
                }
            }
        }
    }

    public static void main(String[] args) throws InterruptedException {
        // Create and start a thread using Runnable
        Thread counterThread = new Thread(new CounterTask(1000));
        counterThread.start();

        // Create and start a thread by extending Thread
        Thread printerThread = new PrinterThread();
        printerThread.start();

        // Wait for both threads to finish
        counterThread.join();
        printerThread.join();

        System.out.println("Final counter value: " + counter);
    }

    // Expose methods for testing
    public static int getCounter() {
        return counter;
    }

    public static void resetCounter() {
        counter = 0;
    }
}
