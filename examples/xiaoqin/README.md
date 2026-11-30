# 小秦：一份真实生日相册的制作切片

[打开完整生日网页](https://happybirthdayxiaoqin.netlify.app/) · [下载可断网打开的小样](https://github.com/linxi-1021/birthday-album-maker/releases/download/v2.0.0/xiaoqin-mini-offline.zip) · [下载最终 v90 手办 GLB](https://github.com/linxi-1021/birthday-album-maker/releases/download/v2.0.0/xiaoqin-figurine-v90.glb)

完整网页有 **36 组照片、3 段视频、10 个二维动作和可旋转的 v90 手办**。这里选的是可复做的一条链：照片 04、三个已确认画风、一份角色建模交接、一段完整的挥手。它保留真人原照及实际生成结果，不是虚构示意。小样默认用随仓库的**早期纹理网格**，不是完整网站镜像；不需要下载大模型就能练习流程。新项目不会自动导入本目录。

## 1 · 同一个手势，四种画面

| 真实原片 | 漫画 | 简洁 Q 版 | 手绘线稿 |
| --- | --- | --- | --- |
| ![白衣眼镜比耶原片](originals/04.jpg) | ![漫画版](generated/comic/04.webp) | ![Q版](generated/chibi/04.webp) | ![线稿版](generated/line/04.webp) |

原始 JPG 为 2267×1279。三张 WebP 依据已发布页面 `DATA.rows` 的同一条 `04_动作参考_眼镜白衣比耶` 精确配对，并非按相似文件名拼组。不要把这张场景照当作手办的唯一设计依据：手办与二维伙伴还用到了各自经过认可的全身参考。

## 2 · 从图到真正的手办

| 版本 / 角色 | 能看什么、能做什么 |
| --- | --- |
| [三视 v1](design/turnaround-v1.png) → [外观定稿 v5](design/approved-v5.png) | 配合[建模交接说明](design/handoff-v1.md)读正背左右、帽后蝴蝶结、包带及重心。这些是概念图。 |
| [早期纹理 GLB](model/early-textured.glb) | 6,165,208 字节，可直接导入 Blender；是本目录 `manifest.json` 使用的真实早期网格。不是最终修模结果。 |
| [v38 可编辑模型档案](https://github.com/linxi-1021/xiaoqin-figurine/tree/0c1c43e07d9898bf94bba984806bb8392c22b6dc/model/v38) | 含 `.blend`、`.glb` 及 172 片的独立预览。本例保留[后视改前/改后](design/back-compare-v38.jpg)、[真实测量](design/hair-check-v38.json)。报告有 308 条边界边及 308 条非流形边；不是打印验收文件。 |
| [生日网页 v90（发布附件）](https://github.com/linxi-1021/birthday-album-maker/releases/download/v2.0.0/xiaoqin-figurine-v90.glb) | 原网页实际使用的模型。从原发布包的 208 个有序分片解压还原；**117,426,584 字节**，SHA-256 `64f7c1082d8c38391afe515008770939d2d532a1b36c9f7b86e0506a8bd073e5`。为避免让每次克隆都带上大文件，完整 GLB 放在 Release。 |

## 3 · 同一角色，单独制作二维动作

[人物母版](actions/character.png) → [真实提示词](actions/waving-prompt.md) → [挥手原始行稿](actions/waving-strip.png) → [4 张透明帧](actions/waving/) → [高清 WebP](actions/waving-hd.webp) / [GIF](actions/waving-hd.gif) / [静帧](actions/waving-hd-still.webp)。

| 0 · 140 ms | 1 · 140 ms | 2 · 140 ms | 3 · 280 ms | 高清播放 |
| --- | --- | --- | --- | --- |
| ![第0帧](actions/waving/00.png) | ![第1帧](actions/waving/01.png) | ![第2帧](actions/waving/02.png) | ![第3帧](actions/waving/03.png) | <img src="actions/waving-hd.gif" width="130" alt="挥手循环"> |

标准帧 192×208；另从高清行稿取帧的发布版为 479×719，都是 4 帧、700 ms 一圈。网页不是让手办骨骼做这段挥手。十个成品动作还包括发呆、跳跃、向左右跑、等待、思考、查看、委屈、东张西望；不要求新相册也做满十个。

**想试十个动作？** [下载十个原生高清 WebP](https://github.com/linxi-1021/birthday-album-maker/releases/download/v2.0.0/xiaoqin-actions-10.zip)，把包内的 `actions/library/` 放到示例副本的同名目录，把[动作索引](action-library.json)的 `actions` 列表赋给 `manifest.json` 中的 `companion.actions`，保留原有 `companion.model`，再构建新版本。索引也记录每个动作的帧尺寸、逐帧时长与来源哈希。

## 4 · 跑通小样，再换成自己的素材

安装仓库 `requirements.txt` 后，从 **skill 仓库根目录**运行。使用新的临时项目，不改案例原件，也无需图像服务、Blender 或公网：

```powershell
$demo = Join-Path ([IO.Path]::GetTempPath()) ("birthday-demo-" + [guid]::NewGuid().ToString("N"))
Copy-Item -LiteralPath "./examples/xiaoqin" -Destination $demo -Recurse
python scripts/album.py build --project "$demo" --output "$demo/publish/mini"
python scripts/album.py verify --folder "$demo/publish/mini"
Invoke-Item -LiteralPath "$demo/publish/mini/index.html"
```

不运行脚本也可以：下载页首 ZIP，**先完整解压**，再双击最外层 `index.html`。打开“手办与动作”，转到背面并播放“和你打招呼”。小样只有 04 一组相册照片，正常情况下不会出现其余 35 组。

要切到成品规格：将下载的 v90 放到**示例副本**的 `model/v90.glb`，把[制作清单](manifest.json)中的 `companion.model` 改为 `model/v90.glb`。把 `actions` 中挥手的 `frames`、`durations_ms` 两项换成 `"animation": "actions/waving-hd.webp"`，再构建到新的 `publish/v90`。这是同一份礼物的新打包，不会修改原网站。下图是该配置在断网本地网页中的实测截图：

![v90 手办与高清动作在同一网页中](../../docs/images/screenshots/xiaoqin-companion.webp)

[素材溯源清单](sources.json)记录每个收录原件的上游相对路径、用途、字节数、SHA-256，以及图片尺寸/动画时序；[项目清单](manifest.json)只列小样实际使用的输入。前者用于核对，后者用于构建，两者不进入公开网页。此案例获准收录，不等于其他人物素材可自动公开或任意再授权。
