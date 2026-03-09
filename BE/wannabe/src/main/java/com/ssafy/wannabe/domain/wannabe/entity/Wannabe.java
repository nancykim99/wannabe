package com.ssafy.wannabe.domain.wannabe.entity;

import com.ssafy.wannabe.common.BaseEntity;
import com.ssafy.wannabe.domain.wannabe.entity.enums.Gender;
import com.ssafy.wannabe.domain.wannabe.entity.enums.Handedness;
import jakarta.persistence.*;
import lombok.AccessLevel;
import lombok.Builder;
import lombok.Getter;
import lombok.NoArgsConstructor;
import org.hibernate.annotations.SQLRestriction;

import java.util.UUID;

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
