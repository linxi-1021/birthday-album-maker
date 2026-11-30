# Birthday Album Maker · 从真人照片到生日礼物

**[打开小秦的生日成品网页 ↗](https://happybirthdayxiaoqin.netlify.app/) ｜ [看真实案例和素材](examples/xiaoqin/README.md) ｜ [下载可离线打开的小样](https://github.com/linxi-1021/birthday-album-maker/releases/download/v2.0.0/xiaoqin-mini-offline.zip) ｜ [查看 Skill 指令](SKILL.md)**

这是制作生日礼物的 **Codex skill**，不是某位寿星的成品网站源码。它把原始照片整理成漫画、Q 版和手绘线稿，再把同一角色做成可旋转手办和能挥手的动作伙伴，最后交付可双击打开的静态网页。已有照片相册、模型或动作都可以从中途接入；只追加一张照片时不必重做全套。

## 从零到成品，按手里的材料开始

| 现在手里有什么 | 下一步 | 实际交付 |
| --- | --- | --- |
| 只有原始照片 | [整理与清单](references/workflow.md) → [三画风提示词](references/prompts.md) | 原图和三版改绘按同一编号配对，示例认可后再做全批 |
| 已认可的人物样张 | [角色定稿与手办建模](references/character-model.md) | 三视图、建模交接、可编辑工程、自包含 GLB，转看正背验收 |
| 角色母版或动作行稿 | [二维动作制作](references/character-actions.md) | 透明分帧、时长、动图与静帧；不假装是骨骼动画 |
| 已有模型或动作 | [把它们接入网页](references/offline-companion.md) | 在相册里转手办、播放动作；也可单出角色页，保留旧站手写留言 |
| 已有发布包，只想补一张 / 换网址 | [增量维护](references/maintenance.md) / [网址与艺术二维码](references/publishing-qr.md) | 仅修改指定版本，保留既有素材与二维码流程 |

**可以这样说：**「使用 `$birthday-album-maker`，把这批照片做成生日礼物。先给我三种画风样张；确认后做一个能转到背面的手办和挥手动作，最后交付离线网页。」

### 小秦真实案例

完整成品包含 36 组照片、3 段视频、10 个二维动作。仓库收录可以跟做的[素材切片](examples/xiaoqin/README.md)：原始 JPG 与三个画风、手办三视和背面修模对照、真实纹理网格、挥手行稿与透明逐帧。下图是把**成品 v90 模型与高清动作**接入本 skill 模板的实测页面；日常克隆附带的是小体积早期网格，完整 v90 放在 [v2.0.0 发布附件](https://github.com/linxi-1021/birthday-album-maker/releases/tag/v2.0.0)。

![离线网页中的可转手办与挥手伙伴](docs/images/screenshots/xiaoqin-companion.webp)

## 基础相册示例：小许

以下保留旧版许嵩示例，用于参考**不启用 3D 和动作**时的模板、四版对照与手机版式；它不是上方链接的小秦成品站。

### 生日礼物开场

![桌面端生日礼物开场](docs/images/screenshots/desktop-opening.webp)

### 相册、表情包、小信与许愿

<details>
<summary>展开查看桌面端完整页面</summary>

![桌面端完整生日相册](docs/images/screenshots/desktop-page.webp)

</details>

<details>
<summary>展开查看手机端效果</summary>

<img src="docs/images/screenshots/mobile-opening.webp" width="320" alt="手机端拆礼物开场">
<img src="docs/images/screenshots/mobile-page.webp" width="320" alt="手机端完整生日相册">

</details>

### 同一张照片，四种样子

每组包含原照片、漫画、简洁 Q 版与手绘简笔画。下面保留了完整的 6 组示例，可点击图片查看。

| 示例 | 原照片 | 漫画 | Q版 | 简笔画 |
| --- | --- | --- | --- | --- |
| 001 | ![001 original](docs/images/styles/001-original.webp) | ![001 comic](docs/images/styles/001-comic.webp) | ![001 chibi](docs/images/styles/001-chibi.webp) | ![001 line](docs/images/styles/001-line.webp) |
| 002 | ![002 original](docs/images/styles/002-original.webp) | ![002 comic](docs/images/styles/002-comic.webp) | ![002 chibi](docs/images/styles/002-chibi.webp) | ![002 line](docs/images/styles/002-line.webp) |
| 003 | ![003 original](docs/images/styles/003-original.webp) | ![003 comic](docs/images/styles/003-comic.webp) | ![003 chibi](docs/images/styles/003-chibi.webp) | ![003 line](docs/images/styles/003-line.webp) |
| 004 | ![004 original](docs/images/styles/004-original.webp) | ![004 comic](docs/images/styles/004-comic.webp) | ![004 chibi](docs/images/styles/004-chibi.webp) | ![004 line](docs/images/styles/004-line.webp) |
| 005 | ![005 original](docs/images/styles/005-original.webp) | ![005 comic](docs/images/styles/005-comic.webp) | ![005 chibi](docs/images/styles/005-chibi.webp) | ![005 line](docs/images/styles/005-line.webp) |
| 006 | ![006 original](docs/images/styles/006-original.webp) | ![006 comic](docs/images/styles/006-comic.webp) | ![006 chibi](docs/images/styles/006-chibi.webp) | ![006 line](docs/images/styles/006-line.webp) |

照片来源记录见 [photo-sources.txt](docs/images/photo-sources.txt)，按 001—006 对应列出。示例仅用于说明制作效果，不代表许嵩本人或相关 IP 权利方参与、授权或推荐本项目；照片、人物肖像及 IP 的相关权利归各自权利人。示例素材不随代码自动取得使用授权。

## 可以做什么

- 整理杂乱照片，生成编号总览、去重记录和素材清单。
- 确认每张照片的主体，先制作示例，认可后再完成全套改绘。
- 为人物制作透明表情包，为所选 IP 制作多姿态装饰。
- 生成可切换画风、点击放大和四版对照的生日相册。
- 保留拆礼物开场、小信、许愿蜡烛和可选视频区域。
- 输出 WebP 网页素材、可上传的静态发布包和上传说明。
- 获得真实网址后，制作 IP 与码点融合的艺术二维码，并保留普通备用码。
- 将中间稿、提示词、报告及成品保存在同一项目根目录，自动生成 `文件夹说明.txt`。

## 如何使用

### 1. 准备环境

从零创作时，改绘与制帧需要绘图工具，建模需要 Blender 或其他能交付真实网格的工具。使用现成素材打包只需 Python 3.10+ 和下面的依赖：

```bash
python -m pip install -r requirements.txt
```

建议在独立虚拟环境中安装。`Pillow` 用于图片处理，`opencv-python` 用于二维码生成与解码。**改绘由 agent 调用图像生成工具完成，Python 脚本本身不会生成漫画。**

### 2. 加载 skill

将此仓库下载为 `birthday-album-maker` 文件夹，放入 Codex 配置的 skills 目录；例如默认配置下的 `~/.codex/skills/birthday-album-maker/`。若你的环境使用其他技能目录，以其实际配置为准。确认 Codex 能发现其中的 [SKILL.md](SKILL.md)。

### 3. 提供照片和称呼

```text
使用 $birthday-album-maker。
素材文件夹：D:\照片
寿星称呼：小林
IP：默认小米
项目输出目录：D:\生日相册制作
请先给我漫画、Q版和简笔画示例，确认后再完成全套。
所有中间产物和最终结果都放在项目输出目录中。
```

称呼和素材目录必填；IP、项目位置和祝福文案可选。多人照片或主体不明确时，agent 会按编号确认人物。不会通过外貌识别身份。

默认沿用现有模板，替换照片、名字和 IP。没有视频或表情包时，隐藏相应区域。

## 基础相册的九步制作流程

| 步骤 | 内容 |
| --- | --- |
| 1. 整理素材 | 复制工作原图、计算哈希、去重、记录损坏文件、制作总览 |
| 2. 确认主体 | 明确每张图要画的人，记录位置、服装和动作 |
| 3. 画风示例 | 制作漫画、Q版、简笔画，等待用户认可 |
| 4. 全套改绘 | 逐张生成、检查细节，保存提示词与修正记录 |
| 5. 人物表情包 | 制作带真实透明通道的日常表情 |
| 6. IP 装饰 | 制作同款 IP 的 Q版与线稿贴纸，装饰开场和内页 |
| 7. 生日网页 | 使用固定模板，加入切换、放大、对照、小信和许愿交互 |
| 8. 打包交付 | 转换 WebP、校验素材路径，生成发布包及上传说明 |
| 9. 网址与二维码 | 获得网址后制作融合艺术码，验证最终文件并提供普通备用码 |

每次完成制作或维护后，在项目根目录更新 `文件夹说明.txt`。输入原文件保留不动；需要改名时同步更新授权页面与清单。

完整角色礼物的建模、动作制作与离线接入见[完整制作入口](SKILL.md)，不要求普通相册执行这些步骤。

## 文件结构

### 本仓库：skill 本身

```text
birthday-album-maker/
├── README.md                     # 使用说明与效果预览
├── SKILL.md                      # agent 执行规范
├── agents/openai.yaml            # 显示名称与默认调用提示
├── assets/
│   ├── birthday-template.html    # 固定生日网页模板
│   ├── default-ip/               # 默认 IP 装饰
│   └── companion/                # 可选动作播放器与内置离线 3D 查看器
├── scripts/                      # 整理、构建、维护及二维码脚本
├── references/                   # 详细流程、提示词与发布说明
├── examples/xiaoqin/             # 可构建的真实案例（不会自动导入）
├── docs/images/                  # README 示例与网页截图
└── requirements.txt
```

### 运行后：独立的生日项目

```text
生日相册制作/
├── 文件夹说明.txt                 # 根据实际目录自动更新
├── manifest.json                 # 素材映射与制作进度
├── originals/                    # 原照片工作副本
├── references/                   # 人物、场景、IP 参考（按需）
├── generated/
│   ├── comic/                    # 漫画 WebP
│   ├── chibi/                    # Q版 WebP
│   └── line/                     # 简笔画 WebP
├── design/、model/、actions/     # 可选：角色设计、手办工程、动作工作帧
├── stickers/                     # 人物透明表情包
├── ip/                           # 所选 IP 透明装饰
├── prompts/                      # 实际生成提示词
├── previews/                     # 总览、示例与预览
├── reports/                      # 校验、操作记录与原始输出备份
├── history/                      # 历史版本（按需）
├── publish/
│   ├── 小林生日网页发布包/
│   │   ├── index.html
│   │   ├── originals/
│   │   ├── generated/
│   │   ├── stickers/
│   │   └── ip/
│   └── 小林生日网页_上传说明.txt
└── qr/                           # 获得网址后生成，含底稿、成品与验证记录
```

目录按实际素材和进度创建；视频存在时会增加相应素材。**仅上传选定发布包，不上传整个项目根目录**，避免公开参考、提示词和备份。

## 脚本与维护

在仓库根目录运行，例如：

```powershell
python scripts/album.py init --source "D:\照片" --project "D:\生日相册制作" --name "小林"

# agent 完成改绘、用户认可示例并更新清单后：
python scripts/album.py webp --project "D:\生日相册制作"
python scripts/album.py build --project "D:\生日相册制作" --output "D:\生日相册制作\publish\小林生日网页发布包"
python scripts/album.py verify --folder "D:\生日相册制作\publish\小林生日网页发布包"
python scripts/album.py describe --project "D:\生日相册制作"
```

`init` 仅整理素材，`build` 仅构建网页；缺少画风、主体确认或示例认可时会拒绝构建。不要用这些命令代替图像生成阶段。

默认 `webp-only` 发布模式保持像素尺寸，质量参数为 85；明确选择 `--mode lightweight` 时才缩小图片。原始工具输出与项目高清文件留在本地。二维码最终位图使用无损 WebP。

已有相册追加照片时，仅补新增图片，更新用户指定的版本，不重新制作全套。详细说明：

- [执行命令与清单](references/workflow.md)
- [追加照片与命名维护](references/maintenance.md)
- [各画风与二维码提示词](references/prompts.md)
- [部署与融合艺术二维码](references/publishing-qr.md)

## 发布与二维码

网页发布包是静态站点，可交给支持静态文件的平台托管。根据生成的上传说明上传完整发布包，并在另一台设备检查图片和交互。

上传照片和视频需要用户授权。没有实际网址时，先交付本地发布包，二维码标记为待完成；不能用本地路径生成供陌生手机访问的网页二维码。

融合艺术二维码的流程为：真实二维码底稿 → 与 IP 材质融合的图像编辑 → 最终交付文件解码验证。它不是给普通二维码加一个外框。原尺寸必须准确解出目标网址；缩小失败会记录，未经实际手机扫码不会宣称已实测。SVG 艺术版可能嵌入位图，不等于纯矢量图。

## 校验

```bash
python scripts/test_workflow.py
python scripts/test_companion.py
```

测试覆盖原有发布与二维码、旧相册增量维护、真实案例指纹、不同角色姓名、模型分片重组、透明帧时序和错误输入。另有[断网浏览器交互测试](references/offline-companion.md#构建与验收)。脚本测试通过不等于浏览器交互与手机扫码已通过，交付前仍应按实际环境检查。

## 示例素材与隐私

小许示例展示基础模板；小秦真实案例经授权保留了真人原照、称呼、角色与作品。`docs/images/` 和 `examples/xiaoqin/` 都不会自动进入新相册。请只使用有权处理和分享的素材，其他人的新相册需要单独确认公开范围。
