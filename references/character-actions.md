# 从角色母版到二维动作

这条线要交的是**可循环播放的透明帧**，不是 GLB 的骨骼动画。输入是确认的全身母版，或用户已有的透明帧/动图。模型只可辅助核对方向。只有贴纸时先创作真实姿态变化，不用整体左右晃动一张静图冒充挥手。

## 先定节拍，再画行稿

1. 列出动作名、动作意图、关键姿态、帧数、逐帧时长与循环落点。例如挥手：放下 → 抬手 → 摆手 → 收回，最后一拍停留稍长。选择 `idle/waving/jumping/…` 等服务于这个礼物的动作，不要求每个相册都做十个。
2. 把已认可的[人物母版](../examples/xiaoqin/actions/character.png)当身份参考，而非照搬教材人物。锁住面部、配饰所在侧、头身比、主色、机位与地线。请绘图工具输出一行 N 格等宽全身姿势，背景透明或单一、人物未使用的色键；无裁切、文字、动作线、掉落饰物和格线。看[真实挥手提示词](../examples/xiaoqin/actions/waving-prompt.md)及[原始色键行稿](../examples/xiaoqin/actions/waving-strip.png)。
3. 在完整行稿上数帧，看手是否真的运动、相邻帧比例是否一致。头、身体与眼镜一起翻转，不等于只转头；“向左跑”先约定指相对屏幕哪一侧。检查对角视线时用鼻尖/眼镜和露出的耳廓，不用整个人物平移伪造转头。

## 切帧、配准、审核

如果已有审核过的分帧，**不要重切**。新行稿可用 Pillow 切等宽槽并统一缩放；从 skill 根目录运行，输入和输出是相对 `--project` 的路径：

```powershell
python scripts/sprite_strip.py --project "D:/生日制作" --strip actions/waving-strip.png --count 4 --output actions/waving-v1 --cell 192 208 --key "#00ffff" --anchor ground
```

- `ground` 将各帧主体底部对齐，同一动作只算一个缩放比例；适合原地挥手。跳跃/行进要保留位移，选 `--anchor slot`，不把每个姿势都钉回地面。原图有透明度就沿用 alpha，否则按色键阈值提取；人物本身含键色时换背景或手工蒙版。`--tolerance` 默认 65（RGB 三通道最大绝对差），不是通用抠图器。槽位不等宽、粘连、缺帧或碰边就先修行稿，不硬切。
- 输出 `00.png`…及 `extraction.json`。在白底和深底看帽边、发丝和手指是否有青边，检查脚底、动作幅度、最后一帧回第一帧；必要时局部去溢色，重新配准。自动切帧只是工作初稿，不承诺复刻案例已手工校正的每一个像素。PNG 工作帧不要丢；目标更大时从高清行稿另切，别放大小图后称原生高清。
- 清单中的 `frames` 就是播放顺序，`durations_ms` 与帧一一对应。相同姿态的停留用时长表示；编码后再打开文件确认真实帧数、透明和节拍。色深有限的 GIF 可作备用，以动态 WebP 作无损彩色主版本。

案例的[四张实际源帧](../examples/xiaoqin/actions/waving/)为 192×208，时序 `140/140/140/280 ms`。成品[高清动态 WebP](../examples/xiaoqin/actions/waving-hd.webp)为另一套从高清源行稿提取的 479×719 帧，并非把 192×208 拉大；另有[静帧](../examples/xiaoqin/actions/waving-hd-still.webp)和[GIF](../examples/xiaoqin/actions/waving-hd.gif)。如何在网页里用帧重编码或直接无损拷贝现成动图，见[接入清单](offline-companion.md)。
