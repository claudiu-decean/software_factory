# Stack guide: java-kotlin

**Tools (Java default):** JDK 21 (Temurin) via Gradle toolchains, Gradle
Kotlin DSL + wrapper, Spotless (google-java-format), `javac -Xlint:all
-Werror`, SpotBugs (max effort), JUnit 5, JaCoCo (80% gate), OWASP
dependency-check (fails on CVSS ≥ 7; needs the `NVD_API_KEY` secret).
CodeQL: `java-kotlin`.

**After scaffolding:**
1. `make setup` generates the Gradle wrapper (requires a local `gradle`
   once). Commit `gradlew`, `gradlew.bat`, and `gradle/wrapper/*`.
2. Rename package `app` to a reverse-DNS package (e.g. `com.acme.<name>`)
   and update `mainClass`.
3. Service: Spring Boot (start.spring.io settings: Gradle-Kotlin, Java 21)
   or Quarkus. Keep the plugins above.

**Kotlin variant:** add `kotlin("jvm")`, replace the Spotless
`googleJavaFormat()` with `ktlint()`, add `io.gitlab.arturbosch.detekt` and
make `lint` run `detekt`; set `kotlin { jvmToolchain(21) }` and
`allWarningsAsErrors = true`.

**Conventions:** immutable value types (records); constructor injection;
no checked exceptions leaking across module boundaries.
