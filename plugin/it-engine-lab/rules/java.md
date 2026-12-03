---
trigger: glob
description: "Java and Kotlin LTS standards, build wrappers, static analysis, and testing"
globs: "**/*.java, **/*.kt, **/pom.xml, **/build.gradle, **/build.gradle.kts"
---

# Java / Kotlin rules

- LTS JDK (17/21) unless the platform pins otherwise; build with Maven or Gradle wrapper
  committed; dependency versions managed centrally (BOM / `dependencyManagement`); no SNAPSHOT
  dependencies in releases.
- Static analysis in CI: Spotless/ktlint formatting, Checkstyle or Detekt, SpotBugs/ErrorProne,
  OWASP dependency-check; tests with JUnit 5, Testcontainers for integration.
- Spring Boot specifics: configuration via profiles and environment, secrets from a vault/secret
  manager, actuator health/metrics exposed on the management port only, graceful shutdown on.
- Immutability by default (records, `final`), explicit nullability (Optional at boundaries,
  Kotlin null-safety), no checked-exception swallowing, structured logging with correlation ids.
- JVM in containers: set `-XX:MaxRAMPercentage`, container-aware GC, readiness after warm-up.
