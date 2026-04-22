# sahibinden-scraper

## 架构约定
- CLI 数值参数应优先在 `main.py` 的 `argparse` 解析阶段完成边界校验，避免把无效值带入 scraping 流程。

## 依赖关系
- 如果修改 `build_parser()` 中的参数定义，需要同步检查 README 的用法说明是否仍然准确。

## 注意事项
- `--concurrency` 不应通过运行时兜底静默修正非法值；非法输入应在命令行解析阶段直接报错退出。
- CLI 数值参数的回归测试集中在 `tests/test_cli_validation.py`，应覆盖 `--concurrency` 和 `--max-pages` 的非法值退出路径、合法值解析路径，以及 `--max-pages` 未提供时保持 `None` 的默认行为。
- CLI 校验测试除了断言 `SystemExit(2)`，还应在入口边界显式验证解析失败不会触发 `async_main()` 等 scraping 路径。
- 当前 MSYS 环境中的默认 `python`/`python3` 解释器不可用；需要验证测试时，应优先使用可用的 Windows Python 解释器并确保已安装测试依赖。
- 当 `build_parser()` 中的数值参数帮助文案调整时，README 中至少要同步更新示例命令和“参数约束”说明，确保文档明确写出 `--concurrency`、`--max-pages` 这类参数必须为 `>= 1` 的整数。
