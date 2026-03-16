# Build stage
FROM maven:3.9-eclipse-temurin-21-jammy AS build
WORKDIR /app
COPY . .
RUN mvn clean package -pl backend-config-server -am -DskipTests

# Run stage
FROM eclipse-temurin:21-jdk-jammy
WORKDIR /app
RUN groupadd -r appuser && useradd -r -g appuser appuser
RUN apt-get update && apt-get install -y curl && rm -rf /var/lib/apt/lists/*
ENV JAVA_OPTS="-Xmx256m -Xms128m"
COPY --from=build /app/backend-config-server/target/backend-config-server-1.0.0-SNAPSHOT.jar app.jar
COPY --from=build /app/config-repo /app/config-repo
RUN chown -R appuser:appuser app.jar /app/config-repo
USER appuser
EXPOSE 8888
HEALTHCHECK --interval=30s --timeout=3s --start-period=60s --retries=3 \
    CMD curl -f http://localhost:8888/actuator/health || exit 1
CMD ["sh", "-c", "java $JAVA_OPTS -jar app.jar"]