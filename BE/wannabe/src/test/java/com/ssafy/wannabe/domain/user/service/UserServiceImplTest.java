package com.ssafy.wannabe.domain.user.service;

import static org.assertj.core.api.Assertions.*;
import static org.mockito.ArgumentMatchers.*;
import static org.mockito.BDDMockito.*;

import java.time.LocalDateTime;
import java.util.Optional;
import java.util.UUID;

import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Nested;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.test.util.ReflectionTestUtils;

import com.ssafy.wannabe.common.exception.BusinessException;
import com.ssafy.wannabe.common.exception.ErrorCode;
import com.ssafy.wannabe.domain.user.dto.response.GoogleUserInfo;
import com.ssafy.wannabe.domain.user.dto.response.UserMeResponse;
import com.ssafy.wannabe.domain.user.entity.User;
import com.ssafy.wannabe.domain.user.entity.enums.OAuthProvider;
import com.ssafy.wannabe.domain.user.repository.UserRepository;

@ExtendWith(MockitoExtension.class)
@DisplayName("UserServiceImpl 단위 테스트")
class UserServiceImplTest {

	@Mock
	private UserRepository userRepository;

	@InjectMocks
	private UserServiceImpl userService;

	private static final UUID USER_ID = UUID.fromString("aaaaaaaa-0000-0000-0000-000000000001");

	private User makeUser() {
		User user = User.builder()
			.id(USER_ID)
			.provider(OAuthProvider.GOOGLE)
			.providerId("google-123")
			.email("test@example.com")
			.nickname("테스트유저")
			.build();
		ReflectionTestUtils.setField(user, "createdAt", LocalDateTime.of(2024, 1, 1, 0, 0, 0));
		return user;
	}

	// ════════════════════════════════════════════════════════════════════════
	// 1. getMe()
	// ════════════════════════════════════════════════════════════════════════

	@Nested
	@DisplayName("내 정보 조회 (getMe)")
	class GetMe {

		@Test
		@DisplayName("존재하는 userId → UserMeResponse 반환")
		void getMe_존재하는유저_응답반환() {
			User user = makeUser();
			given(userRepository.findById(USER_ID)).willReturn(Optional.of(user));

			UserMeResponse response = userService.getMe(USER_ID);

			assertThat(response.id()).isEqualTo(USER_ID);
			assertThat(response.email()).isEqualTo("test@example.com");
			assertThat(response.nickname()).isEqualTo("테스트유저");
			assertThat(response.provider()).isEqualTo(OAuthProvider.GOOGLE);
		}

		@Test
		@DisplayName("존재하지 않는 userId → USER_NOT_FOUND 예외")
		void getMe_존재하지않는유저_예외() {
			given(userRepository.findById(USER_ID)).willReturn(Optional.empty());

			assertThatThrownBy(() -> userService.getMe(USER_ID))
				.isInstanceOf(BusinessException.class)
				.satisfies(e ->
					assertThat(((BusinessException) e).getErrorCode())
						.isEqualTo(ErrorCode.USER_NOT_FOUND));
		}
	}

	// ════════════════════════════════════════════════════════════════════════
	// 2. findOrCreateUser()
	// ════════════════════════════════════════════════════════════════════════

	@Nested
	@DisplayName("유저 조회 또는 생성 (findOrCreateUser)")
	class FindOrCreateUser {

		private final GoogleUserInfo userInfo =
			new GoogleUserInfo("google-123", "test@example.com", "테스트유저");

		@Test
		@DisplayName("기존 유저 → save 호출 없이 기존 유저 반환")
		void findOrCreateUser_기존유저_반환() {
			User existingUser = makeUser();
			given(userRepository.findByProviderAndProviderId(OAuthProvider.GOOGLE, "google-123"))
				.willReturn(Optional.of(existingUser));

			User result = userService.findOrCreateUser(OAuthProvider.GOOGLE, userInfo);

			assertThat(result.getId()).isEqualTo(USER_ID);
			verify(userRepository, never()).save(any(User.class));
		}

		@Test
		@DisplayName("신규 유저 → 새 유저 저장 후 반환")
		void findOrCreateUser_신규유저_저장후반환() {
			User savedUser = makeUser();
			given(userRepository.findByProviderAndProviderId(OAuthProvider.GOOGLE, "google-123"))
				.willReturn(Optional.empty());
			given(userRepository.save(any(User.class))).willReturn(savedUser);

			User result = userService.findOrCreateUser(OAuthProvider.GOOGLE, userInfo);

			assertThat(result.getEmail()).isEqualTo("test@example.com");
			verify(userRepository).save(any(User.class));
		}
	}

	@Nested
	@DisplayName("유저 존재 검증 (validateUserExists)")
	class ValidateUserExists {

		@Test
		@DisplayName("존재하는 userId는 예외 없이 통과한다")
		void validateUserExists_success() {
			given(userRepository.findById(USER_ID)).willReturn(Optional.of(makeUser()));

			assertThatCode(() -> userService.validateUserExists(USER_ID))
				.doesNotThrowAnyException();
		}

		@Test
		@DisplayName("존재하지 않는 userId는 USER_NOT_FOUND 예외를 던진다")
		void validateUserExists_notFound() {
			given(userRepository.findById(USER_ID)).willReturn(Optional.empty());

			assertThatThrownBy(() -> userService.validateUserExists(USER_ID))
				.isInstanceOf(BusinessException.class)
				.satisfies(e -> assertThat(((BusinessException)e).getErrorCode()).isEqualTo(ErrorCode.USER_NOT_FOUND));
		}
	}
}
