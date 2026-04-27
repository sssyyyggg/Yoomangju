package com.ssafy.yoomang.domain.recipe.service;

import com.ssafy.yoomang.domain.recipe.dto.response.LiteratureResponseDto;
import com.ssafy.yoomang.domain.recipe.repository.LiteratureRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;
import java.util.stream.Collectors;

@Service
@RequiredArgsConstructor
@Transactional(readOnly = true)
public class LiteratureService {

    private final LiteratureRepository literatureRepository;

    /**
     * 필터링 내비게이션용 전체 문헌 목록 조회
     */
    public List<LiteratureResponseDto> getAllLiteratureNav() {
        return literatureRepository.findAll().stream()
                .map(LiteratureResponseDto::from)
                .collect(Collectors.toList());
    }
}