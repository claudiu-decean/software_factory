---
name: stack-dotnet
description: >-
  C# and .NET practices for this factory: .NET LTS SDK pinned with
  global.json, slnx and Directory.Build.props (nullable, analyzers,
  warnings as errors), dotnet format, xUnit v3 on Microsoft.Testing.Platform,
  integration tests (WebApplicationFactory, Testcontainers for .NET),
  security pitfalls, NuGet audit, central package management and lock files,
  container publishing, CI, ILogger, and OpenTelemetry. Use when writing,
  testing, reviewing, or setting up C# or .NET code, or when a project picks
  the dotnet stack.
license: MIT
metadata:
  phase: stack
  version: 1.0.0
  stack: dotnet
  sources: [https://dotnet.microsoft.com/en-us/platform/support/policy/dotnet-core, https://learn.microsoft.com/en-us/dotnet/core/tools/global-json, https://learn.microsoft.com/en-us/dotnet/fundamentals/code-analysis/overview, https://learn.microsoft.com/en-us/nuget/consume-packages/central-package-management, https://learn.microsoft.com/en-us/nuget/concepts/auditing-packages, https://learn.microsoft.com/en-us/dotnet/core/testing/migrating-vstest-microsoft-testing-platform, https://xunit.net/docs/getting-started/v3/microsoft-testing-platform, https://learn.microsoft.com/en-us/aspnet/core/test/integration-tests, https://dotnet.testcontainers.org/, https://learn.microsoft.com/en-us/dotnet/core/containers/overview, https://opentelemetry.io/docs/languages/dotnet/]
  verified: 2026-12-30
  next: [build-implement-tdd]
---

# .NET stack

> **Template baseline vs current (2026-12-30):** the scaffold targets
> **.NET 10 LTS** (supported to November 2028), the right default for new
> projects. The November 2026 release is a standard-term (STS) release.
> Adopt it only when you need a specific feature and can upgrade again
> within 24 months. On the .NET 10 SDK, xUnit v3 test projects should run
> on **Microsoft.Testing.Platform (MTP)**, selected in `global.json`.

## Toolchain
| Concern | Tool | Command (via `make`) |
|---|---|---|
| SDK | .NET SDK pinned in `global.json` (`rollForward: latestFeature`) | `dotnet --info` |
| Restore | `dotnet restore` (lock files, `--locked-mode` in CI) | `make setup` |
| Format and style | `dotnet format --verify-no-changes` (`.editorconfig` rules) | `make lint` / `make format` |
| Compile checks | Roslyn analyzers `AnalysisLevel=latest-recommended`, `TreatWarningsAsErrors` | `make typecheck` |
| Tests and coverage | **xUnit v3** on MTP + coverage | `make test` |
| Vulnerabilities | **NuGet audit** (`NuGetAuditMode=all`) + `dotnet list package --vulnerable --include-transitive` | `make audit` |
| Static analysis | CodeQL `csharp` | CI |

## Project layout
```
global.json  <name>.slnx  Directory.Build.props  Directory.Packages.props  .editorconfig
src/<Company>.<Product>/            # rename from App (update .slnx and namespaces)
tests/<Company>.<Product>.Tests/            # unit
tests/<Company>.<Product>.IntegrationTests/ # integration
```
- `Directory.Build.props` holds the shared settings: `Nullable=enable`,
  `TreatWarningsAsErrors=true`, `EnforceCodeStyleInBuild=true`,
  `AnalysisLevel=latest-recommended`, and
  `RestorePackagesWithLockFile=true`.
- **Service:** ASP.NET Core minimal APIs (or controllers) with `TypedResults`,
  the options pattern (`IOptions<T>` with `ValidateOnStart()`), and
  `ProblemDetails` for errors.

## Lint, format, and types
- Nullable reference types are on everywhere. Never use `#nullable
  disable`. Fix warnings rather than reaching for `!`.
- Treat analyzers as errors. Suppress in `.editorconfig` or with
  `[SuppressMessage(..., Justification = "...")]`, never with blanket
  pragmas.
- Async all the way: methods are suffixed `Async`, and public async APIs
  accept a `CancellationToken`. Never use `.Result`, `.Wait()`, or `async
  void` (except event handlers).
- Use `record` or `record struct` for values, and `sealed` by default.
  Primary constructors are fine for DI.

## Unit tests
- **xUnit v3** with `[Fact]`, `[Theory]` + `[InlineData]` or `[MemberData]`,
  and one behavior per test.
- Use MTP mode: add `"test": { "runner": "Microsoft.Testing.Platform" }` to
  `global.json`. `dotnet test` then runs on MTP, and the test project is an
  executable.
- Assertions: xUnit `Assert` (or Shouldly). Use NSubstitute or Moq only at
  boundaries.
- Time: inject `TimeProvider` and use `FakeTimeProvider`
  (Microsoft.Extensions.TimeProvider.Testing) in tests.
- Coverage: the coverage extension or `coverlet`. CI enforces the gate.

## Integration tests
Required for every acceptance criterion that crosses a boundary; see
define-test-plan.
- **Your HTTP API:** `WebApplicationFactory<Program>` (add `public partial
  class Program;`) gives you a real pipeline, with `CreateClient()` and
  overridden services via `WithWebHostBuilder(b =>
  b.ConfigureTestServices(...))`.
- **Databases and queues:** use **Testcontainers for .NET**
  (`Testcontainers.PostgreSql`). Start the container in an
  `IAsyncLifetime` class fixture, apply EF Core migrations, and reset data
  with Respawn or a transaction.
- **HTTP APIs you call:** use a WireMock.Net stub or a fake
  `HttpMessageHandler` registered via `IHttpClientFactory`, and assert on
  the requests.
- Keep integration tests in a separate project, so CI can run them as a
  separate job.

## Security
- `BinaryFormatter` was removed (.NET 9+). Never revive it. Use
  `System.Text.Json` with explicit types, and avoid polymorphic
  deserialization of untrusted input.
- SQL: use EF Core LINQ, or `FromSql($"...")` (interpolation is
  parameterized), never `FromSqlRaw` with concatenated input.
- ASP.NET Core:
  - Use HTTPS redirection with HSTS.
  - Make authentication and authorization default-deny with
    `RequireAuthorization()` on groups.
  - Use antiforgery for browser forms and rate limiting
    (`AddRateLimiter`).
  - Cap request sizes.
- Secrets: user-secrets in development, environment or Key Vault in
  production. Never put secrets in `appsettings.json` in git.
- Run analyzers (security rules are included in `latest-recommended`),
  CodeQL, and NuGet audit on every restore. Fail on vulnerable transitive
  packages.

## Dependencies
- **Central Package Management:** `Directory.Packages.props` with
  `ManagePackageVersionsCentrally=true`, so each project's `PackageReference`
  has no version.
- **Lock files:** `packages.lock.json` per project (committed). CI restores
  with `--locked-mode`.
- Dependabot (nuget) updates the central versions and `global.json`.
  Upgrade majors deliberately (see ops-dependency-upgrade).

## Packaging, Docker, and CI
- Build: `dotnet build -c Release`. Publish: `dotnet publish -c Release`.
  Consider `PublishAot` or `PublishTrimmed` for CLIs and small services,
  and test them, because reflection-heavy libraries break.
- **Containers without a Dockerfile:** `dotnet publish /t:PublishContainer`
  (SDK container support; non-root by default on .NET 8+ images). Or use
  the scaffold's Dockerfile: `mcr.microsoft.com/dotnet/sdk:<ver>` builder
  and a `runtime` or `aspnet:<ver>-noble-chiseled` runtime.
- CI: `actions/setup-dotnet` with `global-json-file`, NuGet cache keyed on
  lock files, then `make lint typecheck test build audit`. The `ci` job is
  the required check.

## Observability
- Use `ILogger<T>` with message templates (`logger.LogInformation("Order
  {OrderId} placed", id)`), never string interpolation. Use source-generated
  `[LoggerMessage]` on hot paths, and JSON console logging in containers.
- OpenTelemetry .NET (`OpenTelemetry.Extensions.Hosting`) with ASP.NET
  Core, HttpClient, and EF Core instrumentation. Export via OTLP. Use
  `System.Diagnostics.Metrics` for custom metrics.
- Health checks: `AddHealthChecks()` with `/health/live` and
  `/health/ready` endpoints.

## Common mistakes
- Sync-over-async (`.Result`), deadlocks, and thread-pool starvation.
- Creating `new HttpClient()` per request (socket exhaustion). Use
  `IHttpClientFactory` or typed clients.
- A `DbContext` that lives too long or is shared across threads. Scope it
  per request.
- Disposing services you did not create, or capturing scoped services in
  singletons (enable `ValidateScopes` in development).
- Swallowing `OperationCanceledException` as an error. Let cancellation
  propagate.
- `DateTime.Now` in logic. Use `TimeProvider` and `DateTimeOffset.UtcNow`.

## Definition of done
- [ ] `make lint typecheck test build audit` green; zero warnings (warnings are errors)
- [ ] Nullable clean without `!` sprinkling; async APIs take `CancellationToken`
- [ ] Unit tests (xUnit v3/MTP); **integration tests** (WebApplicationFactory, Testcontainers) for every boundary AC
- [ ] Central package versions; lock files committed; NuGet audit clean
- [ ] Secrets outside the repo; auth default-deny for services
- [ ] Structured `ILogger` templates; OTel and health checks wired for services
