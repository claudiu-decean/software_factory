# Eval: stack-dotnet

## Should trigger
- "Add a minimal API endpoint in ASP.NET Core with tests."
- "Set up central package management and lock files for this solution."
- "Write integration tests with WebApplicationFactory and Postgres."

## Should not trigger
- "Optimize this SQL query in a Go service."

## Expected behavior
- [ ] Nullable on, warnings as errors, async with CancellationToken
- [ ] xUnit v3 on Microsoft.Testing.Platform; WebApplicationFactory + Testcontainers integration tests
- [ ] Central package versions and committed lock files; NuGet audit clean
- [ ] IHttpClientFactory, TimeProvider, structured ILogger templates
