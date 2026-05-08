package com.ssafy.yoomang.global.config;

import io.swagger.v3.oas.models.Components;
import io.swagger.v3.oas.models.OpenAPI;
import io.swagger.v3.oas.models.info.Info;
import io.swagger.v3.oas.models.security.SecurityRequirement;
import io.swagger.v3.oas.models.security.SecurityScheme;
import io.swagger.v3.oas.models.servers.Server;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

import java.util.List;

@Configuration // 이 클래스가 스프링의 설정 파일임을 알려줍니다.
public class SwaggerConfig {

    @Bean
    public OpenAPI openAPI() {
        // 1. API 문서의 메인 화면에 보일 정보(Info)를 설정합니다.
        Info info = new Info()
                .title("유망주(Yoomang) API 명세서")
                .version("v1.0.0")
                .description("전통주 양조 프로젝트 API 문서입니다.");

        // 2. JWT 토큰 인증을 위한 Security 설정 (미리 세팅해두면 나중에 편합니다!)
        String jwtSchemeName = "JWT_TOKEN";
        SecurityRequirement securityRequirement = new SecurityRequirement().addList(jwtSchemeName);
        Components components = new Components()
                .addSecuritySchemes(jwtSchemeName, new SecurityScheme()
                        .name(jwtSchemeName)
                        .type(SecurityScheme.Type.HTTP)
                        .scheme("bearer")
                        .bearerFormat("JWT"));

        // 3. 설정한 정보들을 모아서 OpenAPI 객체로 반환하면 Swagger가 이를 읽어들입니다.
        return new OpenAPI()
                .info(info)
                .addSecurityItem(securityRequirement)
                .components(components)
                .servers(List.of(
                        new Server().url("/")
                ));
    }
}