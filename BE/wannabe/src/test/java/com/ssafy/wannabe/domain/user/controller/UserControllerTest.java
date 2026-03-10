package com.ssafy.wannabe.domain.user.controller;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.ssafy.wannabe.domain.user.dto.response.RegisterUserResponse;
import com.ssafy.wannabe.domain.user.service.UserService;
import com.ssafy.wannabe.domain.user.service.UserService.RegisterResult;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Nested;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.WebMvcTest;
import org.springframework.boot.test.mock.mockito.MockBean;
import org.springframework.data.jpa.mapping.JpaMetamodelMappingContext;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.MockMvc;

import java.time.OffsetDateTime;
import java.util.UUID;

import static org.mockito.ArgumentMatchers.any;
import static org.mockito.BDDMockito.given;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultHandlers.print;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

@WebMvcTest(UserController.class)
@MockBean(JpaMetamodelMappingContext.class)
@DisplayName("UserController 슬라이스 테스트")
class UserControllerTest {

    @Autowired
    private MockMvc mockMvc;

    @Autowired
    private ObjectMapper objectMapper;

    @MockBean
    private UserService userService;

    private static final UUID USER_ID = UUID.fromString("550e8400-e29b-41d4-a716-446655440000");
    private static final String BASE_URL = "/users";

    // RegisterUserResponse(userId, status, createdAt, updatedAt)
    private RegisterUserResponse makeResponse() {
        return new RegisterUserResponse(
            USER_ID,
            "ACTIVE",
            OffsetDateTime.now(),
            OffsetDateTime.now()
        );
    }

    @Nested
    @DisplayName("유저 등록")
    class RegisterUser {

        @Test
        @DisplayName("신규 사용자 등록 → 201 Created")
        void register_신규사용자_201반환() throws Exception {
            // RegisterResult(response, httpStatus) 순서 주의
            given(userService.register(any()))
                .willReturn(new RegisterResult(makeResponse(), HttpStatus.CREATED));

            mockMvc.perform(post(BASE_URL)
                    .contentType(MediaType.APPLICATION_JSON)
                    .content("""
                                    {"user_id": "%s"}
                                    """.formatted(USER_ID)))
                .andDo(print())
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.code").value(201))
                .andExpect(jsonPath("$.data.user_id").value(USER_ID.toString()))
                .andExpect(jsonPath("$.data.status").value("ACTIVE"))
                .andExpect(jsonPath("$.data.created_at").exists())
                .andExpect(jsonPath("$.data.updated_at").exists());
        }

        @Test
        @DisplayName("기존 사용자 재등록 → 200 OK (멱등성)")
        void register_기존사용자_멱등성_200반환() throws Exception {
            given(userService.register(any()))
                .willReturn(new RegisterResult(makeResponse(), HttpStatus.OK));

            mockMvc.perform(post(BASE_URL)
                    .contentType(MediaType.APPLICATION_JSON)
                    .content("""
                                    {"user_id": "%s"}
                                    """.formatted(USER_ID)))
                .andDo(print())
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.code").value(200))
                .andExpect(jsonPath("$.data.user_id").value(USER_ID.toString()))
                .andExpect(jsonPath("$.data.status").value("ACTIVE"));
        }

        @Test
        @DisplayName("user_id 누락 → 400 Bad Request")
        void register_userId_누락_400반환() throws Exception {
            mockMvc.perform(post(BASE_URL)
                    .contentType(MediaType.APPLICATION_JSON)
                    .content("{}"))
                .andDo(print())
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.code").value(400));
        }
    }
}