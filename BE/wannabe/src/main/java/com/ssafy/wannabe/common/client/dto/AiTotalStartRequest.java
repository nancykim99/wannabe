package com.ssafy.wannabe.common.client.dto;

import com.fasterxml.jackson.annotation.JsonProperty;
import com.fasterxml.jackson.databind.JsonNode;

import java.util.UUID;

/**
 * ⑧ POST {AI_HOST}/analyses/total/start 요청 body.
 *
 * <p>VideoService 가 upload-complete 통보를 받은 뒤 AI 에 전체 분석 시작을 동기 호출할 때 사용합니다.</p>
 */
public record AiTotalStartRequest(

        @JsonProperty("total_analysis_id")
        UUID totalAnalysisId,

        @JsonProperty("s3_bucket")
        String s3Bucket,

        @JsonProperty("s3_key")
        String s3Key,

        @JsonProperty("presignedurl")
        String presignedUrl,

        @JsonProperty("player_info")
        JsonNode playerInfo,

        @JsonProperty("wannabe_id")
        UUID wannabeId,

        @JsonProperty("wannabe_name")
        String wannabeName,

        @JsonProperty("wannabe_handedness")
        String wannabeHandedness,

        @JsonProperty("callback_base_url")
        String callbackBaseUrl

) {}
