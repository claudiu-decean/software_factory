# syntax=docker/dockerfile:1
FROM rust:1-trixie AS build
WORKDIR /src
COPY . .
RUN cargo build --release --locked

FROM gcr.io/distroless/cc-debian13:nonroot
COPY --from=build /src/target/release/{{name}} /app
ENTRYPOINT ["/app"]
