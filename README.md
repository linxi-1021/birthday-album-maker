# Birthday Album Maker · 生日相册制作

用 Codex 把照片做成一份可以在浏览器里拆开的生日礼物。同一张照片可以切换原图、漫画、Q 版和手绘线稿；想让角色动起来，还可以加上挥手动画，或做一个能转到背面看的 3D 手办。

## 成品预览：小秦的生日相册

**[打开生日相册，在线体验 →](https://happybirthdayxiaoqin.netlify.app/)**

这份相册收录了 36 组照片、3 段视频和 10 个角色动作。想知道它是怎么做的，可以[从一张原始照片开始，看三种改绘、手办三视图和挥手分帧](examples/xiaoqin/README.md)。

![小秦的角色展示：左边是可旋转的 3D 手办，右边是二维挥手动画](docs/images/screenshots/xiaoqin-companion.webp)

## 用自己的照片制作

准备一个照片文件夹和寿星称呼。首次使用时，运行下面两条命令安装这个 skill 和依赖（Python 3.10+，建议使用虚拟环境）：

```bash
git clone https://github.com/linxi-1021/birthday-album-maker.git "$HOME/.agents/skills/birthday-album-maker"
python -m pip install -r "$HOME/.agents/skills/birthday-album-maker/requirements.txt"
```

在 Codex 中输入下面这句话，把括号里的内容换成自己的信息：

> 使用 `$birthday-album-maker`，把【照片文件夹】里的照片做成送给【寿星称呼】的生日相册。先给我看漫画、Q 版和线稿样张，确认后再做整本，最后交付能离线打开的网页。

照片改绘需要绘图工具，但只做相册不需要建模。想加手办或动作时，可以从头制作，也可以接入已有素材，见[完整制作流程](SKILL.md)。

## 下载离线小样和素材

- **[离线网页小样（ZIP）](https://github.com/linxi-1021/birthday-album-maker/releases/download/v2.0.0/xiaoqin-mini-offline.zip)**：完整解压后双击 `index.html`，不用安装任何工具。小样含一组照片、早期手办模型和挥手动作，不是整站备份。
- **[成品模型与动作素材](https://github.com/linxi-1021/birthday-album-maker/releases/tag/v2.0.0)**：下载在线相册实际使用的 v90 手办（GLB），或整套 10 个高清动作（动态 WebP）。
