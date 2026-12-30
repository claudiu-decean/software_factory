# Stack guide: dotnet

**Tools:** .NET 10 SDK, `.slnx` solution, `Directory.Build.props` (nullable,
`TreatWarningsAsErrors`, `AnalysisLevel=latest-recommended`, code style
enforced in the build, NuGet audit, lock files), `dotnet format`, xUnit +
coverlet. CodeQL: `csharp`.

**Layout:** `src/App/` (rename to `<Company>.<Product>`), `tests/App.Tests/`.

**After scaffolding:**
1. `make setup` restores packages and creates `packages.lock.json`. Commit it.
2. Rename the projects and namespaces from `App` (update the `.slnx`).
3. Service: ASP.NET Core minimal APIs, `ILogger` with structured logging,
   OpenTelemetry .NET, and options pattern configuration. Integration tests
   with `WebApplicationFactory`.

**Conventions:** async all the way (`Async` suffix); no `#nullable disable`;
use `CancellationToken` on public async APIs.
