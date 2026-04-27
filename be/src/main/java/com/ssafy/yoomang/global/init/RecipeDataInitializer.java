package com.ssafy.yoomang.global.init;

import com.ssafy.yoomang.domain.recipe.repository.RecipeRepository;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.boot.ApplicationArguments;
import org.springframework.boot.ApplicationRunner;
import org.springframework.core.io.ClassPathResource;
import org.springframework.jdbc.datasource.init.ResourceDatabasePopulator;
import org.springframework.stereotype.Component;

import javax.sql.DataSource;

@Slf4j
@Component
@RequiredArgsConstructor
public class RecipeDataInitializer implements ApplicationRunner {

    private final RecipeRepository recipeRepository;
    private final DataSource dataSource;

    @Override
    public void run(ApplicationArguments args) {

        // 데이터가 이미 존재하면 건너뜀
        if (recipeRepository.count() > 0) {
            log.info("✅ 레시피 데이터가 이미 존재하여 초기화를 건너뜁니다.");
            return;
        }

        log.info("⏳ 두 개의 SQL 파일(문헌, 마스터)을 순서대로 실행합니다...");

        try {
            // 🌟 1. 파일 2개를 모두 준비합니다.
            ClassPathResource literatureResource = new ClassPathResource("insert_literature_final.sql");
            ClassPathResource masterResource = new ClassPathResource("insert_master_data_final.sql");

            ResourceDatabasePopulator populator = new ResourceDatabasePopulator();

            // 🌟 2. 순서가 매우 중요합니다! 부모(문헌) -> 자식(레시피, 매핑) 순서로 넣어야 에러가 안 납니다.
            populator.addScript(literatureResource);
            populator.addScript(masterResource);

            populator.setSqlScriptEncoding("UTF-8");
            populator.setContinueOnError(false); // 에러 나면 즉시 중단

            // 🌟 3. 한 번의 커넥션으로 두 파일을 순차적으로 DB에 밀어넣습니다.
            populator.execute(dataSource);

            log.info("🎉 문헌 및 레시피 마스터 데이터 초기화 성공!");

        } catch (Exception e) {
            log.error("🚨 데이터 초기화 중 에러 발생: ", e);
        }
    }
}