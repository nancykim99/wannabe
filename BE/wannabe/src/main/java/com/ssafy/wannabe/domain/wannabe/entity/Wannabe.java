package com.ssafy.wannabe.domain.wannabe.entity;

import java.util.UUID;

import org.hibernate.annotations.SQLRestriction;

import com.ssafy.wannabe.common.BaseEntity;
import com.ssafy.wannabe.domain.wannabe.entity.enums.Gender;
import com.ssafy.wannabe.domain.wannabe.entity.enums.Handedness;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
import lombok.AccessLevel;
import lombok.Builder;
import lombok.Getter;
import lombok.NoArgsConstructor;

@Entity
@Table(name = "wannabes")
@SQLRestriction("deleted_at IS NULL")
@Getter
@NoArgsConstructor(access = AccessLevel.PROTECTED)
public class Wannabe extends BaseEntity {

	@Id
	@GeneratedValue(strategy = GenerationType.UUID)
	@Column(columnDefinition = "uuid", updatable = false)
	private UUID id;

	@Column(nullable = false)
	private String name;

	@Enumerated(EnumType.STRING)
	private Handedness handedness;

	@Enumerated(EnumType.STRING)
	private Gender gender;

	private String imageUrl;

	@Builder
	public Wannabe(String name, Handedness handedness, Gender gender, String imageUrl) {
		this.name = name;
		this.handedness = handedness;
		this.gender = gender;
		this.imageUrl = imageUrl;
	}

	public void update(String name, Handedness handedness, Gender gender, String imageUrl) {
		this.name = name;
		this.handedness = handedness;
		this.gender = gender;
		this.imageUrl = imageUrl;
	}
}
