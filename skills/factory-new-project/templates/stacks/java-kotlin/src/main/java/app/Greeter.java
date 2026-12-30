package app;

/** Builds greetings. */
public final class Greeter {
  private Greeter() {}

  /**
   * Returns a greeting for {@code name}.
   *
   * @throws IllegalArgumentException if the name is blank
   */
  public static String greet(String name) {
    if (name == null || name.isBlank()) {
      throw new IllegalArgumentException("name must not be empty");
    }
    return "Hello, " + name.strip() + "!";
  }
}
