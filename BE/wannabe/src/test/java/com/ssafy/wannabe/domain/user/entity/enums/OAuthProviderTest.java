package com.ssafy.wannabe.domain.user.entity.enums;

import static org.assertj.core.api.Assertions.*;

import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;

@DisplayName("OAuthProvider 단위 테스트")
class OAuthProviderTest {

	@Test
	@DisplayName("소문자 'google' 입력 → GOOGLE 반환")
	void from_소문자_google_반환() {
		assertThat(OAuthProvider.from("google")).isEqualTo(OAuthProvider.GOOGLE);
	}

	@Test
	@DisplayName("대문자 'GOOGLE' 입력 → GOOGLE 반환")
	void from_대문자_GOOGLE_반환() {
		assertThat(OAuthProvider.from("GOOGLE")).isEqualTo(OAuthProvider.GOOGLE);
	}

	@Test
	@DisplayName("지원하지 않는 provider 'kakao' → IllegalArgumentException 발생")
	void from_지원하지않는provider_예외() {
		assertThatThrownBy(() -> OAuthProvider.from("kakao"))
			.isInstanceOf(IllegalArgumentException.class);
	}
}
