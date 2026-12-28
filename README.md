# 记忆回声 · MemoryEcho

> 在自己的电脑里，用 AI 帮助回顾经授权的记忆。它是人工智能模拟，不是真正的亲人、逝者，也不是心理治疗服务。

**当前版本 V0.4 开发预览**，尚非正式商用版本。

记忆回声通过经授权的照片、声音和文字记忆，探索用本地 AI 语音、视频互动回顾珍贵回忆。其目标是保存情感与记忆，而非复活逝者或替代真实的人际关系。

## 功能
- 本地中文语音识别、语音合成、文字对话
- 授权的私人文字记忆；回答可显示记忆来源编号；可主动导入/导出密码加密的文字档案
- 仅当前通话提供多轮上下文；结束后清除上下文，清空会话可移除屏幕聊天记录
- 成年用户本人授权的音色研究实验（现用 ZipVoice 权重仅限非商业）
- 照片快速口型、完整表情及逐帧流式实验；全程显式标注 AI
- 手动打断、摄像头预览、免按键语音检测（真实麦克风尚待实测）
- 默认只绑定本机地址，不使用云服务或付费 AI 接口

## 使用前须知与声明

- [免责声明](DISCLAIMER.md)
- [隐私与数据处理说明](PRIVACY.md)
- [负责任使用指南](RESPONSIBLE_USE.md)
- [素材授权指南](AUTHORIZATION_GUIDE.md)
- [第三方代码与模型许可](THIRD_PARTY.md)
- [安全说明](SECURITY.md)
- [公开发布及服务部署合规检查](COMPLIANCE.md)
- [社区行为准则](CODE_OF_CONDUCT.md)

## Windows 安装
准备 Windows 10/11、64 位 Python 3.11、FFmpeg（加入 PATH）；照片实验另需 Git 和 NVIDIA CUDA 驱动。推荐 8GB 或更大显存，至少 20GB 可用磁盘，首次安装需要网络。
如官方 PyTorch 下载地址在国内无法访问，可执行 `install.cmd gpu-cn`，使用明确固定 SHA-256 的上海交通大学公开镜像 wheel，不关闭 TLS 校验。

1. 双击 `install.cmd` 或 `安装环境.cmd`，建立独立虚拟环境并下载基础模型。
2. 测试通过后双击 `run.cmd`，浏览器打开 http://127.0.0.1:8765/ 。
3. 首次照片实验不会默认安装。阅读 THIRD_PARTY.md 与上游条款后，如确认可仅在本地研究使用，按顺序执行：
   - `.venv\Scripts\python.exe setup_portrait.py --accept-experimental-model-terms`
   - `.venv\Scripts\python.exe setup_muse.py --accept-research-terms`
   - 重启服务。
4. 音色克隆仅在确认非商业研究用途后，另执行 `.venv\Scripts\python.exe setup_models.py --voice-research-noncommercial`。
5. 没有 NVIDIA 显卡可运行 `install.cmd cpu` 安装基本文字和语音功能，不支持照片 GPU 实验。
6. 关闭启动窗口可停止服务，用户可在不使用时结束通话和清空记忆。

基础模型和可选动画权重分别下载，不随源码打包。没有任何授权的第三方真实人物照片、录音或聊天记录随仓库发布。模型授权不等同于开源代码授权。

## 流式实验测试结果
在 RTX 5060 Laptop 8GB 上的虚构示例测试：模型预热后，两轮接口首帧 0.56、0.57 秒，完整约 4.3–4.5 秒，12fps，打断与临时文件清理通过；浏览器流式播放和结束清除通过。AI 播放期间免按键语音会暂停监听以防止回声，因此仍是轮流说话的交互，不是全双工实时通话。详见 BENCHMARK_V04.md。真实性能取决于机器和输入。真实麦克风、真实授权人像、长时间可靠性测试及独立照片模型安装尚未全部完成。基础 CUDA 独立虚拟环境已通过 `server.py --test`；官方模型 CDN 发生 502，使用已校验的本机官方模型缓存完成测试，不能代表任意网络的首次安装下载均通过。中文识别对合成测试的长句仍可能误识别。

## 授权、隐私与安全
只允许成年用户自身声音与照片的明确授权测试，或有相应许可的虚构素材。当前版本不开放第三方或逝者的音容克隆流程。其他人的音容及逝者素材需要独立真实授权及适用法律审查，不能把普通亲属关系等同于数字人格授权。不向未成年人提供虚拟亲属或亲密互动功能，不作医疗、心理治疗、金融或身份服务，不诱导依赖。不提供冒名或自动对外通信功能。

照片和声音由使用者主动选择；当前会话内处理，照片渲染使用本地临时文件并在正常退出/打断时清除。异常断电并不能保证安全擦除，勿在共享电脑处理私密素材。服务仅监听 127.0.0.1，不要公开端口。仓库不含预训练权重，第三方素材、模型和许可参阅 THIRD_PARTY.md；详细隐私边界和档案加密设计见 SECURITY.md。

## English
MemoryEcho is a local-first AI memory-assistance developer preview, explicitly not a real person or a substitute for human relationships. Local voice, text memories, and experimental progressive portrait lip-sync are implemented. Playback and input are turn-taking, not full-duplex. Voice and portrait models are separate optional research downloads; their licences must be reviewed independently. Do not use another person's identity or likeness without verifiable consent. No private assets, model weights, or API credentials are included.
