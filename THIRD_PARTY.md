# 第三方组件与模型来源（待发布审查）

下列组件仅在本地开发环境使用。源码仓库不得包含模型权重、第三方示例音视频、用户数据或完整依赖目录。

| 组件 | 官方来源 | 状态 |
| --- | --- | --- |
| Qwen2.5-0.5B-Instruct | https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct | Apache-2.0，固定版本下载 |
| Sherpa-ONNX | https://github.com/k2-fsa/sherpa-onnx | Python 2.0.4 |
| SenseVoice | https://github.com/FunAudioLLM/SenseVoice | 官方 SenseVoiceSmall 权重使用 FunASR Model Open Source License v1.1（含归属要求）；仍核查具体 ONNX 转换包 |
| ZipVoice | https://github.com/k2-fsa/ZipVoice | 当前 Emilia 训练检查点由维护者确认仅非商业使用（https://github.com/k2-fsa/ZipVoice/issues/190）；不得商业部署或自行分发。候选替代 CosyVoice2 官方模型卡 Apache-2.0，仍需实测。 |
| VITS AISHELL-3 | https://k2-fsa.github.io/sherpa/onnx/tts/pretrained_models/vits.html | AISHELL-3 数据官方 Apache-2.0：https://openslr.org/93；具体 VITS 转换权重仍单独核查 |
| Ditto | https://github.com/antgroup/ditto-talkinghead | Apache-2.0 源码；权重与依赖授权单独审查；InsightFace 官方公开模型仅非商业研究：https://github.com/deepinsight/insightface |
| MuseTalk | https://github.com/TMElyralab/MuseTalk | 源码 MIT；快速口型实验已测试。官方商业 FAQ 明确权重商业用途仍需与 HDTF 确认：https://github.com/TMElyralab/MuseTalk/blob/main/README.md |
| FFmpeg | https://ffmpeg.org/legal.html | 用户自行安装，不随仓库打包 |

开源代码不意味着权重、样例素材或训练数据拥有同一许可。正式发布时保留必要的版权声明，列出准确版本及每项依赖许可。

- CosyVoice2 候选：https://huggingface.co/FunAudioLLM/CosyVoice2-0.5B （Apache-2.0 模型卡，尚未集成）
- Whisper Tiny：https://huggingface.co/openai/whisper-tiny；VAE：https://huggingface.co/stabilityai/sd-vae-ft-mse；均需保留原许可。
