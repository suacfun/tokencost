# 贡献指南

感谢你愿意参与 tokencost！请先阅读以下约定。

## 上手

```bash
git clone <你的 fork 地址>
cd tokencost
python -m unittest discover -s tests -v
python -m tokencost report examples/sample_usage.jsonl
```

项目保持零运行时依赖，请尽量避免引入新的第三方依赖；确有必要时请先开 issue 讨论。

## 流程

1. 在 issue 中描述问题或需求，避免重复劳动；
2. 从 `main` 建分支，分支名如 `feat/jsonl-support`、`fix/prefix-price-match`；
3. 提交前确保测试全绿：`python -m unittest discover -s tests -v`；
4. 新增行为请补充对应测试和文档；
5. 提交 PR，说明动机、改动与验证方式。

## 代码风格

- 遵循 PEP 8，函数与类保持小而清晰；
- 使用类型注解（`from __future__ import annotations`）；
- 用户可见的错误信息用中文，代码标识符用英文；
- 不提交与改动无关的重排/格式化。

## Commit 信息

建议使用 Conventional Commits：

- `feat: ...` 新功能
- `fix: ...` 修复
- `docs: ...` 文档
- `test: ...` 测试
- `chore: ...` 杂项
