FROM rust:slim AS source
WORKDIR /app
COPY Cargo.toml Cargo.lock ./
COPY src ./src

FROM source AS test
RUN cargo test --locked

FROM source AS build
RUN cargo build --locked --release

FROM debian:trixie-slim
COPY --from=build /app/target/release/hello-server /usr/local/bin/hello-server
EXPOSE 8080
ENTRYPOINT ["/usr/local/bin/hello-server"]
