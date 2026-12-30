.DEFAULT_GOAL := help
.PHONY: help setup lint format typecheck test build audit run clean
GRADLE := ./gradlew --no-daemon

help: ## Show targets
	@grep -E '^[a-z-]+:.*##' $(MAKEFILE_LIST) | awk 'BEGIN{FS=":.*## "}{printf "  %-10s %s\n",$$1,$$2}'

setup: ## Create Gradle wrapper if missing, resolve deps
	test -x ./gradlew || gradle wrapper --gradle-version 9.9.4
	$(GRADLE) dependencies > /dev/null

lint: ## Formatting check + SpotBugs
	$(GRADLE) spotlessCheck spotbugsMain

format: ## Apply formatting
	$(GRADLE) spotlessApply

typecheck: ## Compile with all warnings as errors
	$(GRADLE) compileJava compileTestJava

test: ## Tests + coverage report and verification
	$(GRADLE) test jacocoTestReport jacocoTestCoverageVerification

build: ## Build jar
	$(GRADLE) build -x test

audit: ## OWASP dependency-check (set NVD_API_KEY for speed)
	$(GRADLE) dependencyCheckAnalyze

run: ## Run the app
	$(GRADLE) run

clean:
	$(GRADLE) clean
