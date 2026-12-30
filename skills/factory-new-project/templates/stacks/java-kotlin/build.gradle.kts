// Plugin versions: check for updates (Dependabot gradle ecosystem tracks them).
plugins {
    application
    jacoco
    id("com.diffplug.spotless") version "7.2.1"
    id("com.github.spotbugs") version "6.2.5"
    id("org.owasp.dependencycheck") version "12.1.3"
}

group = "app"
version = "0.1.0"

java {
    toolchain { languageVersion = JavaLanguageVersion.of(21) }
}

repositories { mavenCentral() }

dependencies {
    testImplementation(platform("org.junit:junit-bom:5.13.4"))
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
