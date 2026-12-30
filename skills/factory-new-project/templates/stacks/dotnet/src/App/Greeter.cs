namespace App;

/// <summary>Builds greetings.</summary>
public static class Greeter
{
    /// <summary>Returns a greeting for <paramref name="name"/>.</summary>
    /// <exception cref="ArgumentException">If the name is blank.</exception>
    public static string Greet(string name)
    {
        if (string.IsNullOrWhiteSpace(name))
        {
            throw new ArgumentException("name must not be empty", nameof(name));
        }

        return $"Hello, {name.Trim()}!";
    }
}
