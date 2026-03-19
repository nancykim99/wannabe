package com.ssafy.wannabe.domain.wannabe.dto.response;

import java.util.UUID;

import com.fasterxml.jackson.annotation.JsonProperty;
import com.ssafy.wannabe.domain.wannabe.entity.Wannabe;
import com.ssafy.wannabe.domain.wannabe.entity.enums.Gender;
import com.ssafy.wannabe.domain.wannabe.entity.enums.Handedness;

public record WannabeListItemResponse(
	@JsonProperty("wannabe_id")
	UUID wannabeId,

	String name,

	String gender,

	String handedness,

	@JsonProperty("profile_image_url")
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
