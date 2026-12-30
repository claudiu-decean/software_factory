# syntax=docker/dockerfile:1
FROM eclipse-temurin:21-jdk AS build
WORKDIR /src
COPY . .
RUN ./gradlew --no-daemon installDist -x test

FROM gcr.io/distroless/java21-debian12:nonroot
COPY --from=build /src/build/install/{{name}}/lib /app/lib
ENTRYPOINT ["java", "-cp", "/app/lib/*", "app.Main"]
