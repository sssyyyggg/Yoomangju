# 1단계: 빌드 스테이지
FROM node:20-alpine AS build
WORKDIR /app
COPY package*.json ./
RUN npm install
COPY . .
RUN npm run build

# 2단계: 서빙 스테이지 (Nginx 사용)
FROM nginx:stable-alpine
# 빌드 결과물을 Nginx 기본 경로로 복사
COPY --from=build /app/dist /usr/share/nginx/html
# React Router를 위한 기본 설정 (선택 사항)
# COPY nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]