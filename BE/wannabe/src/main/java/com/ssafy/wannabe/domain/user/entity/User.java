package com.ssafy.wannabe.domain.user.entity;

import java.util.UUID;

import org.hibernate.annotations.SQLRestriction;
import org.springframework.data.domain.Persistable;

import com.ssafy.wannabe.common.BaseEntity;
import com.ssafy.wannabe.domain.user.entity.enums.Role;
import com.ssafy.wannabe.domain.user.entity.enums.UserStatus;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
import jakarta.persistence.Transient;
import lombok.AccessLevel;
import lombok.Builder;
import lombok.Getter;
import lombok.NoArgsConstructor;

@Entity
@Table(name = "users")
@SQLRestriction("deleted_at IS NULL")
@Getter
@NoArgsConstructor(access = AccessLevel.PROTECTED)
public class User extends BaseEntity implements Persistable<UUID> {

	@Id
	@Column(columnDefinition = "uuid", updatable = false)
	private UUID id;

	@Column(nullable = false, length = 20)
	private String provider;

	@Column(nullable = false)
	private String providerId;

@Column(nullable = false, unique = true)
	private String email;

	@Column(length = 100)
	private String nickname;

	@Column(columnDefinition = "TEXT")
	private String profileImageUrl;

	@Enumerated(EnumType.STRING)
	@Column(nullable = false, length = 20)
	private Role role = Role.USER;

	@Enumerated(EnumType.STRING)
	@Column(nullable = false)
	private UserStatus status = UserStatus.ACTIVE;

	@Transient
	private boolean isNew = false;

	@Builder
	public User(UUID id, String provider, String providerId,
				String email, String nickname, String profileImageUrl) {
		this.id = id;
		this.provider = provider;
		this.providerId = providerId;
		this.email = email;
		this.nickname = nickname;
		this.profileImageUrl = profileImageUrl;
		this.role = Role.USER;
		this.status = UserStatus.ACTIVE;
		this.isNew = true;
	}

	@Override
	public boolean isNew() {
		return isNew;
	}

	public void updateProfile(String nickname, String profileImageUrl) {
		this.nickname = nickname;
		this.profileImageUrl = profileImageUrl;
	}

	public void updateStatus(UserStatus status) {
		this.status = status;
	}
}
