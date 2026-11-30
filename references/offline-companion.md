# 从已有 GLB / 动作生成离线相册

选择页面类型：有正常的制作清单、想要完整生日相册，用 `build`；只有模型/动作，或只想给一份带手写留言、音乐等定制的旧网页增加入口，用 `companion` 生成独立子页。两者用同一套角色素材声明和离线查看器。

## 接线：只声明真正做好的部分

将 GLB、动作帧或已编码动画复制到**本次制作根目录**，路径相对该目录，统一用 `/`。以下是加入清单的一个字段，不是整份清单：

```json
{
  "companion": {
    "model": "model/web-v1/character.glb",
    "actions": [
      {"id": "waving", "title": "和你打招呼",
       "frames": ["actions/waving/00.png", "actions/waving/01.png", "actions/waving/02.png", "actions/waving/03.png"],
       "durations_ms": [140, 140, 140, 280]},
      {"id": "jumping", "title": "开心蹦一下", "animation": "actions/jump.webp"}
    ]
  }
}
```

- 只有模型：只填 `model`；只有动作：只填 `actions`；都没有就省略 `companion`，普通相册不带 3D 运行库。`companion/` 是发布目录中的保留名，工作输入建议放在 `model/`、`actions/`。
- 每个 `id` 唯一，由小写字母、数字、短横线组成。每个动作在**透明静帧序列 + 毫秒时长**与**实际多帧 WebP/GIF**之间二选一。透明帧须同尺寸、按播放顺序列出；编码后逐帧回读，连续重复姿态请合并时长。成品动图保持字节不变，静帧从第一帧单独导出，避免动画被普通相册的静图转码抹掉。
- `model` 是实际 `.glb`，包含几何和贴图，无外部 URI，不用需另下解码器的压缩扩展。打包器 gzip → 分片为本地经典脚本；浏览器点击后才加载，重组、解压、检长，在支持时校验 SHA-256，再加载纹理和自动取景。不是把 GLB 改后缀，也不是把在线 CDN 嵌进离线页。

## 有成品网页 / 没有照片：单独生成角色页

把上面的 JSON 保存为项目根目录内 `panel.json`，删去没有的项。**不需要**相册照片、`ip_files` 或样张审批。现有定制站先完整复制到 `R/publish/旧页加伙伴`，不要只拷贝 HTML。运行：

```powershell
python scripts/album.py companion --project "D:/生日制作" --config panel.json --output "D:/生日制作/publish/旧页加伙伴/birthday-extra"
python scripts/album.py verify --folder "D:/生日制作/publish/旧页加伙伴/birthday-extra"
```

不改旧页面也能直接打开生成的 `birthday-extra/index.html`。若用户要在旧相册里点进去，只在**副本**合适的位置加 `<a href="birthday-extra/index.html">手办与动作</a>`。保留原首页、留言、音乐和所有旧素材；验证入口与返回，并对照原版留言是否仍在。这个命令不重建照片库、不替你改旧 HTML。若既无源站文件也无可编辑的副本，只能交付独立页，不能承诺已经把它接进线上旧站。

## 构建与验收

```powershell
python scripts/album.py build --project "D:/生日制作" --output "D:/生日制作/publish/v2"
python scripts/album.py verify --folder "D:/生日制作/publish/v2"
```

完整生日页需要 `manifest.json` 中的称呼、已确认主体和画风的照片及装饰 IP。`build` 只打包已经通过创作验收的素材，不会画图、补帧或建模。使用新的版本目录，所有内容在暂存区验证后才交付；不覆盖前一版。`verify` 检查照片引用、动作文件/静帧/时序，并从磁盘真正重组模型核对源字节数和 SHA-256。报告、工作原件、Blender 文件、未发布动作都不进网页。模板、运行库和 Three.js 的 MIT 许可随网站一起复制，无需用户安装 npm。

**离线实测清单：** 复制整个发布包到另一目录，断网，以 `file://` 打开 `index.html`，不要用 localhost 代替。① 拆礼物、切四种画面、放大并对照、许愿；② 查看动作静帧，点击播放/停止，看像素确实随帧变化；③ 打开手办并拖到背面、缩放、自动转动、复位，看贴图未变白、无外部请求；④ 窄屏再测，检查模型打开前不抢占相册加载。可在已安装 Playwright 及 Chromium、Pillow 的环境运行 `python scripts/test_browser.py --page "发布目录/index.html"`（针对同时带相册、模型、动作的页面）。桌面窄视口不是实体手机；浏览器需要 WebGL 2 与 gzip 解压支持，缺失时报告原因，不承诺所有内置浏览器均可用。

**上线另验：** 只分享选定发布文件夹。得到实际 HTTPS 网址后再验公开访问和图片/动作/模型；如果项目需要音乐，用获准的本地音频并在用户交互后播放，视频准备浏览器可解码的文件与海报。已有成品的背景音乐、逐图留言、高清视频/下载与二维码是案例附加项，不是本扩展的默认构建能力。二维码须由本次真实网址生成并对最终文件解码。

**维护查看器时才需要 Node：** 运行 `cd scripts/viewer-src`、`npm ci`、`npm run build`，重建仓库自带的浏览器 bundle。源码使用固定版本的 Three.js、GLTFLoader、OrbitControls；`embedded-images.cjs` 在加载内嵌 bufferView 纹理时直接解码，避免本地页明明有模型却丢掉原彩贴图。变更运行库后再测纹理、键盘旋转与两种视口。
