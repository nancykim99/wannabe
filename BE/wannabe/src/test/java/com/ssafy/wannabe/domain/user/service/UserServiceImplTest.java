package com.ssafy.wannabe.domain.user.service;

import static org.assertj.core.api.Assertions.*;
import static org.mockito.BDDMockito.*;

import java.util.Optional;
import java.util.UUID;

import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.ArgumentCaptor;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

import com.ssafy.wannabe.domain.user.dto.response.GoogleUserInfo;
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

	private static final OAuthProvider PROVIDER = OAuthProvider.GOOGLE;
	private static final String PROVIDER_ID = "google-provider-id-123";
	private static final String EMAIL = "tester@wannabe.com";
	private static final String NICKNAME = "Tester";

	@Test
	@DisplayName("provider/providerId가 존재하면 기존 유저를 반환한다")
	void findOrCreateUser_returnsExistingUser() {
		GoogleUserInfo userInfo = new GoogleUserInfo(PROVIDER_ID, EMAIL, NICKNAME);
		User existingUser = User.builder()
			.id(UUID.randomUUID())
			.provider(PROVIDER)
			.providerId(PROVIDER_ID)
			.email(EMAIL)
			.nickname(NICKNAME)
			.build();

		given(userRepository.findByProviderAndProviderId(PROVIDER, PROVIDER_ID))
			.willReturn(Optional.of(existingUser));

		User result = userService.findOrCreateUser(PROVIDER, userInfo);

		assertThat(result).isSameAs(existingUser);
		then(userRepository).should(never()).save(any(User.class));
	}

	@Test
	@DisplayName("유저가 없으면 새 유저를 생성하고 저장한다")
	void findOrCreateUser_createsNewUser() {
		GoogleUserInfo userInfo = new GoogleUserInfo(PROVIDER_ID, EMAIL, NICKNAME);
		ArgumentCaptor<User> userCaptor = ArgumentCaptor.forClass(User.class);

		given(userRepository.findByProviderAndProviderId(PROVIDER, PROVIDER_ID))
			.willReturn(Optional.empty());
		given(userRepository.save(any(User.class)))
			.willAnswer(invocation -> invocation.getArgument(0));

		User result = userService.findOrCreateUser(PROVIDER, userInfo);

		then(userRepository).should().save(userCaptor.capture());
		User savedUser = userCaptor.getValue();
		assertThat(savedUser.getId()).isNotNull();
		assertThat(savedUser.getProvider()).isEqualTo(PROVIDER);
		assertThat(savedUser.getProviderId()).isEqualTo(PROVIDER_ID);
		assertThat(savedUser.getEmail()).isEqualTo(EMAIL);
		assertThat(savedUser.getNickname()).isEqualTo(NICKNAME);
		assertThat(result).isSameAs(savedUser);
	}
}
