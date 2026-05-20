// 패키지: com.ssafy.yoomang.domain.chat.dto.request
package com.ssafy.yoomang.domain.chat.dto.request;

import com.fasterxml.jackson.annotation.JsonProperty;
import lombok.AllArgsConstructor;
import lombok.Getter;

@Getter
@AllArgsConstructor
public class FastApiChatRequestDto {

    @JsonProperty("session_id")
    private String sessionId;

    private String question;

    @JsonProperty("liquor_type")
    private String liquorType;

}