package app;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;

import org.junit.jupiter.api.Test;

class GreeterTest {
  @Test
  void returnsGreeting() {
    assertEquals("Hello, Ada!", Greeter.greet("Ada"));
  }

  @Test
  void rejectsBlankName() {
    assertThrows(IllegalArgumentException.class, () -> Greeter.greet("  "));
  }
}
