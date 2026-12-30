---
name: stack-java-kotlin
description: >-
  Java and Kotlin on the JVM for this factory: JDK LTS through Gradle
  toolchains, Gradle Kotlin DSL with version catalogs and the wrapper,
  Spotless, javac -Werror, SpotBugs, detekt and ktlint for Kotlin, JUnit
  unit tests, integration tests (Testcontainers, Spring Boot test slices,
  WireMock), security pitfalls, OWASP dependency-check, dependency locking,
  packaging, Docker, CI, and Micrometer and OpenTelemetry. Use when writing,
  testing, reviewing, or setting up Java or Kotlin code, or when a project
  picks the java-kotlin stack.
license: MIT
metadata:
  phase: stack
  version: 1.0.0
  stack: java-kotlin
  sources: [https://www.oracle.com/java/technologies/java-se-support-roadmap.html, https://adoptium.net/support/, https://docs.gradle.org/current/userguide/toolchains.html, https://docs.gradle.org/current/userguide/version_catalogs.html, https://docs.gradle.org/current/userguide/dependency_locking.html, https://docs.junit.org/current/user-guide/, https://java.testcontainers.org/, https://spotbugs.readthedocs.io/, https://detekt.dev/docs/intro, https://owasp.org/www-project-dependency-check/, https://opentelemetry.io/docs/zero-code/java/agent/]
  verified: 2026-12-30
  next: [build-implement-tdd]
---

# Java / Kotlin stack

> **Template baseline vs current (2026-12-30):** the scaffold uses JDK 21
> LTS, JUnit 5, and Gradle wrapper 9.0.0. **JDK 25** (September 2025) is
> the newest LTS. **JUnit 6** (Java 17 baseline, unified versioning) is
> current, and Gradle 9.x has had several minor releases since 9.0 (9.4
> added Java 26 support). JDK 21 is still fully supported. For new
> projects, prefer **JDK 25** and JUnit 6, and regenerate the wrapper with
> the current Gradle.

## Toolchain
| Concern | Tool | Command (via `make`) |
|---|---|---|
| JDK | Temurin, selected by **Gradle toolchains** (`java { toolchain { languageVersion = JavaLanguageVersion.of(21) } }`) | n/a |
| Build | **Gradle** Kotlin DSL + wrapper (commit `gradlew*`, `gradle/wrapper/*`) | `make build` |
| Format | **Spotless** (google-java-format; ktlint for Kotlin) | `make format` / `make lint` |
| Compile checks | `javac -Xlint:all -Werror` (Kotlin: `allWarningsAsErrors = true`) | `make typecheck` |
| Bugs | **SpotBugs** (+ FindSecBugs plugin); Kotlin: **detekt** | `make lint` |
| Tests and coverage | **JUnit** (Jupiter) + **JaCoCo** (80% gate) | `make test` |
| Vulnerabilities | **OWASP dependency-check** (fails on CVSS ≥ 7, needs `NVD_API_KEY`) | `make audit` |
| Static analysis | CodeQL `java-kotlin` | CI |

## Project layout
```
settings.gradle.kts  build.gradle.kts  gradle/libs.versions.toml  gradlew  gradle/wrapper/
src/main/java/<reverse-dns>/...     src/test/java/...     (Kotlin: src/main/kotlin)
src/integrationTest/java/...        # separate source set (or Gradle JVM test suites)
```
- Rename the scaffold's `app` package to reverse DNS (`com.acme.<name>`),
  and update `mainClass`.
- **Service:** Spring Boot (start.spring.io, Gradle Kotlin DSL, same JDK)
  or Quarkus. Keep the factory's quality plugins when you merge their build
  files.
- Multi-module: put convention plugins in `build-logic/`, and never copy
  and paste between `build.gradle.kts` files.

## Lint, format, and types
- `-Xlint:all -Werror`: deprecations and unchecked casts fail the build, so
  fix the cause rather than suppressing it.
- Use nullability annotations (JSpecify `@NullMarked` at package level, as
  JUnit 6 does). Enable NullAway (Error Prone) for strict null checking.
- Prefer records for value types, `sealed` interfaces plus pattern-matching
  `switch` for closed hierarchies, and `final` by default.
- **Kotlin:**
  - Apply `kotlin("jvm")` and set `kotlin { jvmToolchain(21) }` with
    `allWarningsAsErrors`.
  - Run detekt and ktlint (via Spotless) in `lint`.
  - Avoid `!!`. Use `require`/`check` for invariants.

## Unit tests
- Use JUnit Jupiter with `@Test` and `@DisplayName`, and
  `@ParameterizedTest` with `@MethodSource` or `@CsvSource` for tables of
  cases.
- Assertions: AssertJ (`assertThat(x).isEqualTo(...)`) for readable
  failures. Kotlin: kotest assertions or AssertJ, and `runTest` for
  coroutines (JUnit 6 also supports `suspend` test functions).
- Mock only at boundaries, with Mockito (Java) or MockK (Kotlin). Prefer
  constructor injection plus fakes over deep mocking.
- Inject a `java.time.Clock`; never call `Instant.now()` directly in
  logic.

## Integration tests
Required for every acceptance criterion that crosses a boundary; see
define-test-plan.
- Use a separate source set or test suite (`integrationTest`), wired into
  `check`. In CI it can run as its own job.
- **Testcontainers** (`org.testcontainers:postgresql`) for real databases,
  Kafka, and Redis. Spring Boot can bind them with `@ServiceConnection`.
  Reuse one container per class or suite, and run migrations
  (Flyway/Liquibase) as in production.
- **Your HTTP API:** `@SpringBootTest(webEnvironment = RANDOM_PORT)` plus
  `RestClient`/`WebTestClient`, or slices (`@WebMvcTest`,
  `@DataJpaTest`) for narrower boundaries.
- **HTTP APIs you call:** **WireMock** stubs; assert on the requests you
  send. Never call real third parties in CI.

## Security
- **Never deserialize untrusted data with Java serialization**
  (`ObjectInputStream`). Use JSON with explicit types, and in Jackson,
  disable default typing.
- XML: disable DTDs and external entities (XXE) on every parser factory.
- SQL: use `PreparedStatement`, JPA parameters, or jOOQ binds, never string
  concatenation, and never concatenate JPQL or HQL with input.
- Spring Security: deny by default, keep CSRF on for browser sessions, and
  expose only the actuator endpoints you need (on a separate port).
- Run SpotBugs with **FindSecBugs**, CodeQL in CI, and OWASP
  dependency-check (set the `NVD_API_KEY` secret, or CI is slow and
  rate-limited).
- Secrets come from the environment or a vault (Spring Cloud Vault, or
  your cloud's secret manager), never `application.yml` in git.

## Dependencies
- Keep a **version catalog** (`gradle/libs.versions.toml`) with every
  version in one place. Use BOMs through `platform(...)` for Spring and
  Jackson families.
- Enable **dependency locking** (`dependencyLocking { lockAllConfigurations() }`,
  then `./gradlew dependencies --write-locks`) for reproducible builds.
  Optionally add Gradle dependency verification
  (`gradle/verification-metadata.xml`).
- Dependabot (gradle) updates the catalog and the wrapper. Review majors
  with release notes (see ops-dependency-upgrade).

## Packaging, Docker, and CI
- Build: `./gradlew build` produces the jar (Spring Boot: `bootJar`). Make
  archives reproducible (`isPreserveFileTimestamps = false`,
  `isReproducibleFileOrder = true`).
- Docker (`--docker` add-on): the builder is `eclipse-temurin:<lts>-jdk`;
  the runtime is `gcr.io/distroless/java<lts>-debian12:nonroot`. Use Spring
  Boot layered jars for cache-friendly layers, or **Jib** to build without
  a Dockerfile.
- CI: `actions/setup-java` (Temurin), `gradle/actions/setup-gradle` for
  caching, then `make lint typecheck test build audit`. The `ci` job is the
  required check.
- JVM flags in containers: the JVM respects container limits; set
  `-XX:MaxRAMPercentage=75`.

## Observability
- Logging: SLF4J with Logback (or Log4j 2) as JSON (Spring Boot
  `logging.structured.format.console=ecs` or a logstash encoder), with
  MDC request IDs.
- Metrics: Micrometer (Spring Boot Actuator), exposed as Prometheus or
  OTLP.
- Traces: the **OpenTelemetry Java agent**
  (`-javaagent:opentelemetry-javaagent.jar`) auto-instruments HTTP, JDBC,
  and messaging, configured with `OTEL_*` env variables.
- Health: Actuator `/actuator/health/{liveness,readiness}` for Kubernetes
  probes.

## Common mistakes
- Catching `Exception` and logging it without rethrowing, or wrapping
  checked exceptions so they lose their cause (`new X(e)` keeps it, so use
  that).
- `Optional` as a field or parameter type (use it for return values only),
  or `Optional.get()` without a check.
- Mutable static state and singletons that make tests order-dependent.
- N+1 queries with JPA lazy loading. Use fetch joins or entity graphs, and
  assert query counts in integration tests.
- `equals`/`hashCode` on JPA entities based on mutable fields.
- Blocking calls on reactive or coroutine threads (WebFlux, Kotlin
  `Dispatchers.Default`).

## Definition of done
- [ ] `make lint typecheck test build audit` green locally and in CI
- [ ] No new warnings (Werror), SpotBugs/detekt clean or justified
- [ ] Unit tests for logic; **integration tests** (Testcontainers / Spring slices / WireMock) for every boundary AC
- [ ] Versions in the catalog; lock state updated; wrapper committed
- [ ] No Java deserialization of untrusted input; XML parsers hardened
- [ ] Structured logs, Actuator health, OTel agent configured for services
