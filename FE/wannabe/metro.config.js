const { getDefaultConfig } = require('expo/metro-config');

const config = getDefaultConfig(__dirname);

// react-native-fast-tflite: .tflite 모델 파일을 asset으로 번들링
config.resolver.assetExts.push('tflite');

// Windows 환경에서 watchman 대신 node 파일 감시자 사용
config.watcher = {
  healthCheck: {
    enabled: false,
  },
};

module.exports = config;
