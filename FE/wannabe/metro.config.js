const { getDefaultConfig } = require('expo/metro-config');

const config = getDefaultConfig(__dirname);

// react-native-fast-tflite: .tflite 모델 파일을 asset으로 번들링
config.resolver.assetExts.push('tflite');

module.exports = config;
