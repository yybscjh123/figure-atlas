# 参与 Figure Atlas

可以用中文或英文提交反馈。先检索[现有问题](https://github.com/yybscjh123/figure-atlas/issues)，再用[问题表单](https://github.com/yybscjh123/figure-atlas/issues/new/choose)说明如何复现。建议附上目标尺寸、脚本命令、Python 与 Pillow 版本，必要时附一张自绘 SVG。有改进建议也可直接[写下使用场景](https://github.com/yybscjh123/figure-atlas/issues/new)。

不要提供受限论文原图、未公开稿件、患者数据或含凭据的下载链接。

## 本地检查

在仓库根目录执行。使用 Python 3.10+。在独立环境中安装 Pillow。预检本身仅使用标准库。

```sh
python3 .github/check_docs.py
python3 -m pip install "Pillow>=9.1"
python3 -m unittest discover -s benchmark -p "test_*.py"
python3 scripts/preflight.py benchmark/example/figure.svg --mm 180 120
```

## 提交改动

从 `main` 新建分支，每次集中解决一个问题。图表改动请附最小的合成数据、生成脚本与目标尺寸，区分数值变化与视觉变化。请注明引用来源和使用条件。

请在 Pull Request 中列出实际运行的命令、结果和尚未验证的环境。涉及使用方式时同步更新[项目说明](../README.md)，涉及第三方材料时保留署名和许可。
