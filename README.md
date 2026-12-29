# Skills

个人通用 Codex Skills 集合，收录可在不同项目中复用的工具和工作流程。

## Skill 列表

| Skill | 用途 |
| --- | --- |
| [`repo-blog`](./repo-blog/SKILL.md) | 分析仓库源码，撰写带配图的中文技术博客，或生成可按章节跳读的离线专题站。 |

## 使用示例

将所需 Skill 的整个目录复制到 `~/.codex/skills/`。如果设置了 `CODEX_HOME`，则复制到 `$CODEX_HOME/skills/`。

在 Codex 中打开要分析的项目，输入以下请求。

```text
$repo-blog 为当前仓库规划一个中文技术专题，列出各章要回答的问题和对应的源码入口。只给提纲。
```
