//모션 데이터(JSON)를 비동기로 불러와 엑세스 가능하게 하는 훅입니다. 분석 페이지 진입 시 로딩됩니다.
import { useState, useEffect } from 'react';

// 관절 하나의 3D 좌표 데이터 타입
// 이 관절이 카메라에 보이는지 여부(확률)를 나타냅니다. ?가 붙었으니 이 데이터는 "있을 수도 있고, 없을 수도 있다"는 뜻입니다.
export interface Landmark {
  x: number;
  y: number;
  z: number;
  visibility?: number;
}

// 훅에서 반환할 정제된 전체 데이터 포맷 (프레임 단위의 랜드마크 배열)
// 최종적으로 우리가 스켈레톤을 그릴 때 쓸 깔끔한 데이터 형식입니다. (프레임들의 배열 덩어리)
export type MotionData = Landmark[][];

// 백엔드 서버가 보내주는 원본 JSON의 복잡한 구조를 타입스크립트에게 미리 알려주는 명세서
interface ServerJsonResponse {
  timeline: {
    fps: number;
    total_frames: number;
  };
  pose_2d: {
    frames: Array<{
      frame_index: number;
      time_sec: number;
      landmarks: Landmark[];
    }>;
  };
}

//State 준비
export function useMotionData(dataUrl: string) {
  // useMotionData: 주소(dataUrl)를 받아서 작동하는 훅입니다.
  // 실제 스켈레톤에 던져줄 프레임별 랜드마크 배열 상태
  const [data, setData] = useState<MotionData | null>(null);

  // 비디오 싱크용 FPS 정보 등 원본 메타 상태 (필요 시 반환)
  // fps: 서버 데이터(timeline)에서 초당 프레임 수(FPS)를 뽑아와 저장할 곳입니다. 비디오 재생 속도와 아바타 움직임의 싱크를 맞출 때 아주 중요하게 쓰입니다. (기본값은 30)
  const [fps, setFps] = useState<number>(30);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<Error | null>(null);

  //데이터 받아와서 필요한 것만 꺼내기
  useEffect(() => {
    async function fetchData() {
      try {
        setLoading(true);
        // JSON 데이터 비동기 호출
        const response = await fetch(dataUrl);
        //주소로fetch(요청)해서 json을 받아와서 필요한 것만 꺼내서 ServerJsonResponse 모양이라고 저장
        const json: ServerJsonResponse = await response.json(); //타입 지정
        //안전장치 서버가 준 데이터에 frames가 진짜로 존재하는지 확인
        if (json.pose_2d && json.pose_2d.frames) {
          // pose_2d.frames 배열을 순회하며 순수 랜드마크 배열만 뽑아내어 새로운 2차원 배열로 만듭니다.
          //프레임 지금 필요안하니까 & 관절좌표만 추출
          const extractedFrames = json.pose_2d.frames.map((frame) => frame.landmarks);
          //관절좌표 배열을 데이터에저장
          setData(extractedFrames);
          //프레임 정보 저장(안주면 기본값 30)
          setFps(json.timeline?.fps || 30);
        } else {
          //에러처리
          throw new Error('JSON 응답에 pose_2d.frames 데이터가 없습니다.');
        }
      } catch (err) {
        setError(err instanceof Error ? err : new Error('Unknown error loading motion data'));
      } finally {
        setLoading(false);
      }
    }

    if (dataUrl) {
      fetchData();
    }
  }, [dataUrl]);
  //화면(컴포넌트)에 전달하는 값들을 반환
  return { data, fps, loading, error };
}
