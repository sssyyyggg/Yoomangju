# 1단계: 빌드 스테이지
FROM eclipse-temurin:17-jdk-jammy AS build

WORKDIR /app
COPY . .

# 권한 부여 및 빌드 (테스트 제외로 속도 향상)
RUN chmod +x ./gradlew
RUN ./gradlew clean bootJar -x test

# 2단계: 실행 스테이지 (JRE만 사용해 가볍게 구성)
FROM eclipse-temurin:17-jre-jammy
WORKDIR /app
# 빌드 스테이지에서 생성된 JAR 파일만 복사
COPY --from=build /app/build/libs/*.jar app.jar

# JVM 메모리 최적화 옵션 추가 (16GB 서버 환경 고려)
ENTRYPOINT ["java", "-Xms512m", "-Xmx2g", "-Xms2g", "-jar", "app.jar"]