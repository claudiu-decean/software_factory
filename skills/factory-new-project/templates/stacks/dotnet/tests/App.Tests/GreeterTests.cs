using App;
using Xunit;

namespace App.Tests;

public class GreeterTests
{
    [Fact]
    public void GreetReturnsGreeting() => Assert.Equal("Hello, Ada!", Greeter.Greet("Ada"));

    [Fact]
    public void GreetRejectsBlankName() => Assert.Throws<ArgumentException>(() => Greeter.Greet("  "));
}
