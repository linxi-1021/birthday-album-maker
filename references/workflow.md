# 执行与清单

## 命令

从skill目录运行（路径可为中文和空格，始终引用）：

```powershell
python scripts/album.py init --source "D:\照片" --project "D:\照片\生日礼物制作" --name "小林"
python scripts/album.py webp --project "D:\照片\生日礼物制作"
python scripts/album.py build --project "D:\照片\生日礼物制作" --output "D:\照片\生日礼物制作\publish\小林生日网页发布包"
python scripts/album.py verify --folder "D:\照片\生日礼物制作\publish\小林生日网页发布包"
```

指定非默认IP加 `--ip "角色名称"`。init不生成改绘图，build也不调用图像模型：生成阶段由agent使用内置imagegen完成，并回填清单。不能仅运行脚本就报告九步全部完成。

`manifest.json`核心字段：

```json
{
  "name": "称呼",
  "ip_name": "小米",
  "sample_approved": false,
  "rows": [
    {"id":"001", "name":"001_照片", "original":"originals/001.jpg",
     "subject":"画面左侧黑衣、趴在手臂上睡觉的人", "subject_confirmed":true,
     "comic":"generated/comic/001.webp", "chibi":"generated/chibi/001.webp",
     "line":"generated/line/001.webp", "status":"complete"}
  ],
  "stickers":[{"src":"stickers/01.webp","title":"开心"}],
  "videos":[], "ip_files":["ip/01.webp"], "excluded":[], "publish_url":null
}
```

路径全部相对制作目录，不可包含 `..` 逃逸。每次生成后立即记录实际成品和提示词；不要等批次最后统一记录。生成失败时不填假的完成路径。subject描述采用画面位置、衣服、姿势，不把姓名身份识别当成模型事实。

## 验证与恢复

- 重复图仅记为排除，不删除源文件；相似但不同的图不按完全重复处理。
- 整理前检查来源范围；包含历史制作目录的输入不能盲目递归。
- 模糊图不能擅自补造人物细节，复杂歧义先确认。
- 重做某个画风保存新版本并更新对应字段，不影响其他画风。
- 透明图用alpha极值及浅底预览检查。全黑线稿在深底看似空白时，改用浅底预览判断。
- build拒绝未确认主体、未认可示例、缺失画风/素材。状态字段用于进度管理，实际文件存在性才是最终依据。
- 每次发布使用新输出目录；修改网页模板需留存上版，模板更改默认不属于只换三项的任务。

数据清单、总览和提示词留在制作目录，发布包不包含这些文件。发布报告保存在 `reports/release.json`。

## 上传说明文件

build自动在发布包同级生成“姓名生日网页_上传说明.txt”（如“小秦生日网页_上传说明.txt”），写入实际发布包路径和IP。已有同名说明时使用发布包名称区分版本。说明只指导上传，不代表已部署。

生成完每批素材后执行webp命令，统一转换generated、stickers、ip、previews和qr里的非WebP图片，并更新manifest。图像生成工具的原始输出保存到reports/image-source-backups；originals中的输入照片不改。若同名WebP已存在，脚本拒绝覆盖，需要使用版本化文件名。

## 与已完成流程对齐

默认发布模式为webp-only；额外缩小/缩略图/首屏等待须单独明确选择。追加、原图命名与页面同步见 [maintenance.md](maintenance.md)。每批只生成新增照片，不重做已认可画风，不修改未指定发布版本。

## 所有产物统一归档

所有输出在唯一项目根目录R下；build输出必须在R/publish或其他R内子目录，二维码命令必须提供--project R，maintain命令必须提供--project-root R。上传说明是发布包旁的文件，也必须在R内。脚本拒绝外部路径。原图输入可来自外部，工作副本、图像生成工具的原始输出、提示词、修正版本、校验记录都复制进R。

## 完整角色礼物

要做手办与动作，先在工作目录保存独立的母版与建模交接；`init` 只扫描照片、视频，不读取 GLB。准备好其中一项后，将可选 `companion` 加入清单，见[离线网页接入](offline-companion.md)。不设置该项仍按原基础模板构建。
