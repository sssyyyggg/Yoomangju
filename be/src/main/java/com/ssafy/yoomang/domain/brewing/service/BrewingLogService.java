package com.ssafy.yoomang.domain.brewing.service;

import com.ssafy.yoomang.domain.brewing.dto.request.BrewingLogRequest;
import com.ssafy.yoomang.domain.brewing.dto.response.BrewingLogResponse;
import com.ssafy.yoomang.domain.brewing.entity.BrewingLog;
import com.ssafy.yoomang.domain.brewing.entity.BrewingStatus;
import com.ssafy.yoomang.domain.brewing.repository.BrewingLogRepository;
import com.ssafy.yoomang.domain.recipe.entity.Literature;
import com.ssafy.yoomang.domain.recipe.entity.Recipe;
import com.ssafy.yoomang.domain.recipe.repository.LiteratureRepository;
import com.ssafy.yoomang.domain.recipe.repository.RecipeRepository;
import com.ssafy.yoomang.domain.user.entity.User;
import com.ssafy.yoomang.domain.user.repository.UserRepository;
import com.ssafy.yoomang.domain.user.service.UserService;
import com.ssafy.yoomang.global.exception.CustomException;
import com.ssafy.yoomang.global.exception.ErrorCode;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;
import java.util.stream.Collectors;

@Slf4j
@Service
@RequiredArgsConstructor
@Transactional(readOnly = true)
public class BrewingLogService {

    private final BrewingLogRepository brewingLogRepository;
    private final RecipeRepository recipeRepository;
    private final UserRepository userRepository;
    private final UserService userService;
    // 🌟 추가: 문헌 조회를 위한 레포지토리
    private final LiteratureRepository literatureRepository;

    // 1. 생성
    @Transactional
    public BrewingLogResponse createLog(Long userId, BrewingLogRequest request) {
        User user = userRepository.findById(userId).orElseThrow();
        Recipe recipe = recipeRepository.findById(request.getRecipeId()).orElseThrow();

        // 🌟 추가: 전달받은 literatureId로 문헌을 조회하여 이름(title) 추출
        String literatureName = null;
        if (request.getLiteratureId() != null) {
            Literature literature = literatureRepository.findById(request.getLiteratureId())
                    .orElseThrow(() -> new CustomException(ErrorCode.LITERATURE_NOT_FOUND)); // 적절한 에러 코드로 변경하세요
            literatureName = literature.getTitle();
        }

        BrewingLog log = BrewingLog.builder()
                .user(user)
                .recipe(recipe)
                .literatureName(literatureName) // 🌟 추출한 이름을 스냅샷으로 저장
                .title(request.getTitle())
                .startDate(request.getStartDate())
                .expectedEndDate(request.getExpectedEndDate())
                .status(BrewingStatus.IN_PROGRESS)
                .memo(request.getMemo())
                .build();

        return BrewingLogResponse.from(brewingLogRepository.save(log));
    }

    // 2. 내 양조 일지 전체 목록 조회
    public List<BrewingLogResponse> getMyLogs(Long userId) {
        return brewingLogRepository.findAllByUserIdOrderByCreatedAtDesc(userId)
                .stream()
                .map(BrewingLogResponse::from)
                .collect(Collectors.toList());
    }

    // 3. 상세 조회
    public BrewingLogResponse getLogDetail(Long userId, Long logId) {
        BrewingLog log = findAndVerifyOwner(userId, logId);
        return BrewingLogResponse.from(log);
    }

    // 5. 삭제
    @Transactional
    public void deleteLog(Long userId, Long logId) {
        BrewingLog log = findAndVerifyOwner(userId, logId);
        brewingLogRepository.delete(log);
    }

    // 공통 로직: 일지 존재 여부 및 소유권 확인
    private BrewingLog findAndVerifyOwner(Long userId, Long logId) {
        BrewingLog log = brewingLogRepository.findById(logId)
                // 🌟 예시: 팀에서 만든 예외 클래스로 변경
                .orElseThrow(() -> new CustomException(ErrorCode.LOG_NOT_FOUND));

        if (!log.getUser().getId().equals(userId)) {
            // 🌟 예시: 권한 없음 예외로 변경
            throw new CustomException(ErrorCode.FORBIDDEN_ACCESS);
        }
        return log;
    }

    // 4. 수정
    @Transactional
    public BrewingLogResponse updateLog(Long userId, Long logId, BrewingLogRequest request) {
        BrewingLog brewingLog = findAndVerifyOwner(userId, logId);

        BrewingStatus oldStatus = brewingLog.getStatus();
        BrewingStatus newStatus = request.getStatus();

        // 🌟 추가: 수정 시에도 문헌 ID가 넘어오면 이름을 새로 갱신
        String literatureName = brewingLog.getLiteratureName();
        if (request.getLiteratureId() != null) {
            Literature literature = literatureRepository.findById(request.getLiteratureId())
                    .orElseThrow(() -> new CustomException(ErrorCode.LITERATURE_NOT_FOUND));
            literatureName = literature.getTitle();
        }

        // 🌟 변경된 이름까지 포함하여 update
        brewingLog.update(request.getTitle(), request.getExpectedEndDate(), newStatus, request.getMemo(), literatureName);

        // ... 경험치 로직 유지
        return BrewingLogResponse.from(brewingLog);
    }
}