# 1단계: 빌드 스테이지
FROM eclipse-temurin:17-jdk-jammy AS build

WORKDIR /app

# Gradle 캐시 최적화
COPY gradlew .
COPY gradle gradle
COPY build.gradle .
COPY settings.gradle .

RUN chmod +x ./gradlew

# dependency 다운로드 캐싱
RUN ./gradlew dependencies --no-daemon || true

# 실제 프로젝트 복사 및 빌드
COPY . .
RUN chmod +x ./gradlew # gradlew 권한 재부여
RUN ./gradlew clean bootJar -x test --no-daemon

# 2단계: 실행 스테이지 (JRE만 사용해 가볍게 구성)
FROM eclipse-temurin:17-jre-jammy
WORKDIR /app
# 빌드 스테이지에서 생성된 JAR 파일만 복사
COPY --from=build /app/build/libs/*.jar app.jar

# JVM 메모리 최적화 옵션 추가 (16GB 서버 환경 고려)
ENTRYPOINT ["java", "-Xms512m", "-Xmx2g", "-jar", "app.jar"]