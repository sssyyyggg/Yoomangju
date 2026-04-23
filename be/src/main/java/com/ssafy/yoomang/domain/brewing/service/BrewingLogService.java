package com.ssafy.yoomang.domain.brewing.service;

import com.ssafy.yoomang.domain.brewing.dto.request.BrewingLogRequest;
import com.ssafy.yoomang.domain.brewing.dto.response.BrewingLogResponse;
import com.ssafy.yoomang.domain.brewing.entity.BrewingLog;
import com.ssafy.yoomang.domain.brewing.entity.BrewingStatus;
import com.ssafy.yoomang.domain.brewing.repository.BrewingLogRepository;
import com.ssafy.yoomang.domain.recipe.entity.Recipe;
import com.ssafy.yoomang.domain.recipe.repository.RecipeRepository;
import com.ssafy.yoomang.domain.user.entity.User;
import com.ssafy.yoomang.domain.user.repository.UserRepository;
import com.ssafy.yoomang.global.exception.CustomException;
import com.ssafy.yoomang.global.exception.ErrorCode;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;
import java.util.stream.Collectors;

@Service
@RequiredArgsConstructor
@Transactional(readOnly = true)
public class BrewingLogService {

    private final BrewingLogRepository brewingLogRepository;
    private final RecipeRepository recipeRepository;
    private final UserRepository userRepository;

    // 1. 생성
    @Transactional
    public BrewingLogResponse createLog(Long userId, BrewingLogRequest request) {
        User user = userRepository.findById(userId).orElseThrow();
        Recipe recipe = recipeRepository.findById(request.getRecipeId()).orElseThrow();

        BrewingLog log = BrewingLog.builder()
                .user(user)
                .recipe(recipe)
                .title(request.getTitle())
                .startDate(request.getStartDate())
                .expectedEndDate(request.getExpectedEndDate())
                .status(BrewingStatus.IN_PROGRESS) // 초기 상태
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

    @Transactional
    public BrewingLogResponse updateLog(Long userId, Long logId, BrewingLogRequest request) {
        BrewingLog log = findAndVerifyOwner(userId, logId);

        // 위에서 만든 update 메서드 사용!
        log.update(request.getTitle(), request.getExpectedEndDate(), request.getStatus(), request.getMemo());

        return BrewingLogResponse.from(log);
    }
}