FROM eclipse-temurin:21-jre-jammy
WORKDIR /app
COPY target/hello-gateway.jar app.jar
USER 10001
EXPOSE 8080
ENTRYPOINT ["java", "-XX:ActiveProcessorCount=2", "-jar", "app.jar"]
