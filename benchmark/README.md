# Visual comparison · 01

在本目录运行 `python inputs/export.py`，依赖 scikit-learn 和 pandas。数据来自 [Wisconsin Diagnostic Breast Cancer](https://doi.org/10.24432/C5DW2B)（Wolberg、Mangasarian、Street 与 Street，UCI，CC BY 4.0），使用 scikit-learn 分发版本，取十项 mean 特征并将类别改为英文。只做描述性可视化。运行 `python verify.py` 可独立计算参考值。

1. 将相同的 [英文指令](inputs/task1.txt) 和 CSV 发给各独立会话，分别指定要执行的 Skill。保持相同宿主模型、画幅、出图数量与一次目视修订机会。记录可用工具、模型和版本。禁用外部付费后端。没有实际执行的工具不得入榜。
2. 冻结每组最终图，再随机打乱，去除方法名和文件元数据。评阅时先看全图五秒，再放大，最后检查灰度。按同一输出宽度比较。
3. 单独列科学错误，包括样本数、效应量方向和缺失值误读。严重错误的图不能因美观获推荐。视觉偏好按层次、清晰度、审美分别打 1–5 分，1 表示需要重画，3 表示可读但需要修改，5 表示无需明显修改。保留每项原始票，不按缺失分数排名。
4. 解盲并报告实现限制。对比完整流程，不把不同代码、模型、参考资源带来的差异归因于某条指令。单次结果只代表样例。建议后续加入同一工作流有无参考图的消融，每个独立任务随机重复至少三次并交换顺序。

建议对照 [K-Dense Scientific Visualization](https://github.com/K-Dense-AI/scientific-agent-skills)、[Academic Figure](https://github.com/HututuWorks/academic-figure)、[Engineering Figure Agent](https://github.com/heyu-233/engineering-figure-agent)。不将纯图像模型虚拟成实际 API 实验。

## 离线盲评

把各组匿名、无签名的 PNG 作为输入。在命令行中执行 `python gallery.py "Method A=a.png" "Method B=b.png" --seed 4381`，用浏览器打开生成的 review.html，揭晓前不要查看同目录中的答案 JSON。工具只隐藏页面显示的标签，不清除文件元数据，不用于保密评审。
