// Plugin versions: check for updates (Dependabot gradle ecosystem tracks them).
plugins {
    application
    jacoco
    id("com.diffplug.spotless") version "8.12.0"
    id("com.github.spotbugs") version "6.5.15"
    id("org.owasp.dependencycheck") version "13.1.0"
}

group = "app"
version = "0.1.0"

java {
    toolchain { languageVersion = JavaLanguageVersion.of(25) }
}

repositories { mavenCentral() }

dependencies {
    testImplementation(platform("org.junit:junit-bom:6.1.3"))
    testImplementation("org.junit.jupiter:junit-jupiter")
    testRuntimeOnly("org.junit.platform:junit-platform-launcher")
}

application { mainClass = "app.Main" }

tasks.withType<JavaCompile>().configureEach {
    options.compilerArgs.addAll(listOf("-Xlint:all", "-Werror"))
}

tasks.test {
    useJUnitPlatform()
    finalizedBy(tasks.jacocoTestReport)
}

tasks.jacocoTestCoverageVerification {
    violationRules { rule { limit { minimum = "0.80".toBigDecimal() } } }
}

spotless {
    java {
        googleJavaFormat()
        removeUnusedImports()
    }
}

spotbugs {
    ignoreFailures = false
    effort = com.github.spotbugs.snom.Effort.MAX
}

dependencyCheck {
    failBuildOnCVSS = 7.0f
    nvd { apiKey = System.getenv("NVD_API_KEY") ?: "" }
}
