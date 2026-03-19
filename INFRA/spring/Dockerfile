# 1) 빌드 스테이지
FROM eclipse-temurin:17.0.17_10-jdk AS build
WORKDIR /app

# gradle wrapper와 설정 먼저 복사 (캐시 효율)
COPY gradlew .
COPY gradle gradle
COPY build.gradle settings.gradle ./

# 의존성 먼저 다운로드 (소스 변경 시 캐시 재사용)
RUN chmod +x gradlew && ./gradlew dependencies --no-daemon

# 소스 복사
COPY src ./src

# 빌드 (테스트 제외)
RUN ./gradlew clean bootJar -x test --no-daemon

# JAR 파일 복사
RUN mkdir -p /app/target && \
    find /app/build/libs -name "*.jar" -not -name "*-plain.jar" -exec cp {} /app/target/app.jar \;

# 2) 런타임 스테이지
FROM eclipse-temurin:17.0.17_10-jre
WORKDIR /app

COPY --from=build /app/target/app.jar app.jar

EXPOSE 8080

ENTRYPOINT ["sh", "-c", "java $JAVA_OPTS -jar /app/app.jar"]
