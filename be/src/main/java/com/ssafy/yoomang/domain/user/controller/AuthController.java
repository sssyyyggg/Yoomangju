package com.ssafy.yoomang.domain.user.controller;

import com.ssafy.yoomang.domain.user.dto.SignupRequestDto;
import com.ssafy.yoomang.domain.user.dto.SignupResponseDto;
import com.ssafy.yoomang.domain.user.service.AuthService;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequiredArgsConstructor
@RequestMapping("/api/auth")
public class AuthController {

    private final AuthService authService;

    @PostMapping("/signup")
    public ResponseEntity<SignupResponseDto> signup(
            @Valid @RequestBody SignupRequestDto requestDto
    ) {
        SignupResponseDto response = authService.signup(requestDto);
        return ResponseEntity.ok(response);
    }
}