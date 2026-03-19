package com.ssafy.wannabe.domain.wannabe.service;

import static org.assertj.core.api.Assertions.*;
import static org.mockito.BDDMockito.*;

import java.util.List;
import java.util.Optional;
import java.util.UUID;

import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.test.util.ReflectionTestUtils;

import com.ssafy.wannabe.common.exception.BusinessException;
import com.ssafy.wannabe.common.exception.ErrorCode;
import com.ssafy.wannabe.domain.user.entity.User;
import com.ssafy.wannabe.domain.user.repository.UserRepository;
import com.ssafy.wannabe.domain.wannabe.dto.response.WannabeListItemResponse;
import com.ssafy.wannabe.domain.wannabe.entity.Wannabe;
import com.ssafy.wannabe.domain.wannabe.entity.enums.Gender;
import com.ssafy.wannabe.domain.wannabe.entity.enums.Handedness;
import com.ssafy.wannabe.domain.wannabe.repository.WannabeRepository;

@ExtendWith(MockitoExtension.class)
@DisplayName("WannabeServiceImpl 단위 테스트")
class WannabeServiceImplTest {

	@Mock
	private UserRepository userRepository;

	@Mock
	private WannabeRepository wannabeRepository;

	@InjectMocks
	private WannabeServiceImpl wannabeService;

	private static final UUID USER_ID = UUID.fromString("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa");
	private static final UUID WANNABE_ID_1 = UUID.fromString("bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb");
	private static final UUID WANNABE_ID_2 = UUID.fromString("cccccccc-cccc-cccc-cccc-cccccccccccc");

	@Test
	@DisplayName("이름 오름차순 워너비 목록을 DTO로 매핑해 반환한다")
	void getWannabes_success() {
		Wannabe alcaraz = makeWannabe(
			WANNABE_ID_1,
			"Carlos Alcaraz",
			Gender.MALE,
			Handedness.RIGHT,
			"https://cdn.wannabe.com/players/alcaraz.jpg"
		);
		Wannabe federer = makeWannabe(
			WANNABE_ID_2,
			"Roger Federer",
			Gender.MALE,
			Handedness.RIGHT,
			"https://cdn.wannabe.com/players/federer.jpg"
		);

		given(userRepository.findById(USER_ID)).willReturn(Optional.of(mock(User.class)));
		given(wannabeRepository.findAllByOrderByNameAsc()).willReturn(List.of(alcaraz, federer));

		List<WannabeListItemResponse> result = wannabeService.getWannabes(USER_ID);

		assertThat(result).hasSize(2);
		assertThat(result.get(0).name()).isEqualTo("Carlos Alcaraz");
		assertThat(result.get(0).wannabeId()).isEqualTo(WANNABE_ID_1);
		assertThat(result.get(0).gender()).isEqualTo("MALE");
		assertThat(result.get(0).handedness()).isEqualTo("RIGHT");
		assertThat(result.get(0).profileImageUrl()).isEqualTo("https://cdn.wannabe.com/players/alcaraz.jpg");
		assertThat(result.get(1).name()).isEqualTo("Roger Federer");

		then(wannabeRepository).should().findAllByOrderByNameAsc();
	}

	@Test
	@DisplayName("요청 유저가 없으면 USER_NOT_FOUND 예외를 던진다")
	void getWannabes_userNotFound() {
		given(userRepository.findById(USER_ID)).willReturn(Optional.empty());

		assertThatThrownBy(() -> wannabeService.getWannabes(USER_ID))
			.isInstanceOf(BusinessException.class)
			.extracting("errorCode")
			.isEqualTo(ErrorCode.USER_NOT_FOUND);

		then(wannabeRepository).shouldHaveNoInteractions();
	}

	private Wannabe makeWannabe(UUID id, String name, Gender gender, Handedness handedness, String imageUrl) {
		Wannabe wannabe = Wannabe.builder()
			.name(name)
			.gender(gender)
			.handedness(handedness)
			.imageUrl(imageUrl)
			.build();
		ReflectionTestUtils.setField(wannabe, "id", id);
		return wannabe;
	}
}
