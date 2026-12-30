# Skills

个人通用 Codex Skills 集合，收录可在不同项目中复用的工具和工作流程。

## Skill 列表

| Skill | 用途 |
| --- | --- |
| [`repo-blog`](./repo-blog/SKILL.md) | 撰写中文技术博客或生成离线专题站。默认交付两个独立视图。项目图解用图标和中文动作展现全景、调用与数据流转，技术视图沿同一案例深入接口、结构体、方法和验证步骤。可单独指定其中一个视图。 |

`repo-blog` 的[活体范本（Living Exemplar）](./repo-blog/references/exemplar.md)分别示范长文论证、架构构图和手绘表达。构思时选一处最容易误解的机制，交稿前用同一个读者问题复查图文。

## 使用示例

将所需 Skill 的整个目录复制到 `~/.codex/skills/`。如果设置了 `CODEX_HOME`，则复制到 `$CODEX_HOME/skills/`。

在 Codex 中打开要分析的项目，输入以下请求。

```text
$repo-blog 为当前仓库规划一个中文专题，选一条真实路径，分别列出项目图解的全景和调用数据流详图，以及技术视图中对应的接口、类型与方法。只给提纲。
```
