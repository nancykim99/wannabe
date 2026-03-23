package com.ssafy.wannabe.domain.wannabe.dto.response;

import java.util.UUID;

import com.fasterxml.jackson.annotation.JsonProperty;
import com.ssafy.wannabe.domain.wannabe.entity.Wannabe;
import com.ssafy.wannabe.domain.wannabe.entity.enums.Gender;
import com.ssafy.wannabe.domain.wannabe.entity.enums.Handedness;

import io.swagger.v3.oas.annotations.media.Schema;

@Schema(description = "워너비 목록 아이템")
public record WannabeListItemResponse(
	@JsonProperty("wannabe_id")
	@Schema(description = "워너비 UUID", example = "3fa85f64-5717-4562-b3fc-2c963f66afa6")
	UUID wannabeId,

	@Schema(description = "선수 이름", example = "Carlos Alcaraz")
	String name,

	@Schema(description = "성별", example = "MALE")
	String gender,

	@Schema(description = "주손", example = "RIGHT")
	String handedness,

	@JsonProperty("profile_image_url")
	@Schema(description = "프로필 이미지 URL", example = "https://cdn.wannabe.com/players/alcaraz.jpg")
	String profileImageUrl
) {
	public static WannabeListItemResponse from(Wannabe wannabe) {
		return new WannabeListItemResponse(
			wannabe.getId(),
			wannabe.getName(),
			toName(wannabe.getGender()),
			toName(wannabe.getHandedness()),
			wannabe.getImageUrl()
		);
	}

	private static String toName(Gender gender) {
		return gender == null ? null : gender.name();
	}

	private static String toName(Handedness handedness) {
		return handedness == null ? null : handedness.name();
	}
}
