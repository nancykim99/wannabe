// import { useEffect } from 'react';
import axios from 'axios';

const STATIC_USER_ID = 'eb3246ac-9747-4216-b5cb-103231611cca';
const STATIC_SUB_ANALYSIS_ID = 'dddddddd-0000-0000-0000-000000000001';

async function testFetch() {
  try {
    const res = await axios.get(
      `http://70.12.246.92:8080/api/v1/analyses/${STATIC_SUB_ANALYSIS_ID}/sub`,
      { headers: { 'X-User-Id': STATIC_USER_ID } },
    );
    const frames = res.data.data.result_json.pose_2d.frames;
    let minX = 1000,
      maxX = -1000,
      minY = 1000,
      maxY = -1000,
      minZ = 1000,
      maxZ = -1000;
    frames.slice(0, 10).forEach((f) => {
      f.landmarks.forEach((l) => {
        if (l.x < minX) minX = l.x;
        if (l.x > maxX) maxX = l.x;
        if (l.y < minY) minY = l.y;
        if (l.y > maxY) maxY = l.y;
        if (l.z < minZ) minZ = l.z;
        if (l.z > maxZ) maxZ = l.z;
      });
    });
    console.log({ minX, maxX, minY, maxY, minZ, maxZ });
  } catch (e) {
    console.error(e.response ? e.response.data : e.message);
  }
}

testFetch();
