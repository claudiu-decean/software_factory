# Eval: stack-java-kotlin

## Should trigger
- "Add a Spring Boot endpoint with integration tests using Testcontainers."
- "Set up Gradle with a version catalog and SpotBugs."
- "Convert this Java module to Kotlin with detekt."

## Should not trigger
- "Write a Python script to parse logs."

## Expected behavior
- [ ] Gradle toolchains, version catalog, dependency locking, wrapper committed
- [ ] JUnit unit tests plus Testcontainers/Spring slices/WireMock integration tests
- [ ] No Java deserialization of untrusted input; XML parsers hardened
- [ ] Micrometer/OTel agent and Actuator health for services
