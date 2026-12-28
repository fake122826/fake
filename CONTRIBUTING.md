# 参与开发

欢迎使用虚构人物及合成语音提交软件问题、可复现测试与源码贡献。请勿上传第三方真实人物的照片、音色、私人聊天、档案、密钥或日志。不要将 MIT 源码授权理解为对预训练模型、训练数据或真实身份素材的许可；详情见 THIRD_PARTY.md 和 SECURITY.md。

本地基础检查：

- Python 3.11: `python -m unittest -v test_memory_archive`
- Node.js: `node test_vad.js`、`node test_profile.js`
- `python -m py_compile server.py memory_archive.py portrait_mode.py muse_service.py muse_worker.py muse_stream_lab.py avatar_worker.py`
- 安装模型后可以按 README 运行端到端实验测试。测试会临时启动本机服务，不要同时占用测试端口。

面向公共 issue 的截图及音视频请仅用自行制作的虚构素材。不要承诺治疗效果、真实身份复现、对未成年人提供虚拟亲属或商用受限模型。
