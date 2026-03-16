# Use base Java image
# Build stage
FROM maven:3.9-eclipse-temurin-21-jammy AS build
WORKDIR /app
COPY . .
RUN mvn clean package -pl backend-product-service -am -Dmaven.test.skip=true

# Run stage
FROM eclipse-temurin:21-jdk-jammy
WORKDIR /app
RUN groupadd -r appuser && useradd -r -g appuser appuser
RUN apt-get update && apt-get install -y curl && rm -rf /var/lib/apt/lists/*
ENV JAVA_OPTS="-Xmx512m -Xms256m"
COPY --from=build /app/backend-product-service/target/backend-product-service-1.0.0-SNAPSHOT.jar app.jar
RUN chown appuser:appuser app.jar
USER appuser
EXPOSE 8085
HEALTHCHECK --interval=30s --timeout=3s --start-period=60s --retries=3 \
    CMD curl -f http://localhost:8085/actuator/health || exit 1
CMD ["sh", "-c", "java $JAVA_OPTS -jar app.jar"]