# 活体范本（Living Exemplar）

用一篇经得起反复阅读的成稿，检验自己的讲解能否让读者做出判断。用户指定的范文、站点格式和交付范围优先。旧稿用于了解现状，只有已经认可的部分才能作为其他稿件的参照。

## 按问题选范本

| 这次要解决什么问题 | 打开哪里 | 观察什么 |
| --- | --- | --- |
| 技术长文怎样讲透一个机制 | [Wine & Chord《Claude Code 和 Codex 的 Prompt Cache》](https://www.wineandchord.com/books/prompt-cache/) · [源码仓库](https://github.com/WineChord/books) | 看下面的段落对照。要做长网页时再看正文入口、随读目录、图表和上下文如何衔接。 |
| 系统分工和一次执行怎样分开画 | [小林 coding · DevFlow AI 项目架构](https://www.xiaolincoding.com/project/devflow.html#项目架构) | 上下分层看职责，横向编号看一次请求。[调用详图](figures.md#调用与数据流转详图)继续放大同一步。 |
| 图怎样配合论证 | [长文配图目录](https://github.com/WineChord/books/tree/63aa5d8acd933f5d247a6179dc7d4400bbe0d5c7/docs/public/prompt-cache/assets)与原文相邻段落 | 看读者带着哪一个疑问看图，图上能找出什么关系，读完下一段能作什么判断。评价画面要打开对应原图。 |
| 手绘图如何表现动作与分支 | 优先看用户认可的同系列原图。无参照时见[场景样图](../assets/paper-sample.png)和[分支样图](../assets/branch-sample.png) | 前者用同一个键和两件道具表现执行与等待，后者把“在／不在”紧贴分岔。按[手绘流程](image.md)验样。精确连线按[技术制图指南](technical-diagrams.md)做。 |

## 从范文取一处，带回自己的案例

选最难讲清的一处，实际读对应片段。用一句工作笔记记下“读者容易把什么混为一谈，范文怎样拆开，本篇用哪个值验证”。只需提纲时把做法落实到提纲和图的用途。离线或页面改版时，可直接用下表与下方例子。没有看过原页或成图，不声称做过视觉比对。

| 范文中的位置（固定版本） | 可迁移的做法 | 向自己的稿子提问 |
| --- | --- | --- |
| [开篇和总览](https://github.com/WineChord/books/blob/63aa5d8acd933f5d247a6179dc7d4400bbe0d5c7/docs/public/prompt-cache/index.html#L373-L393) | 从反复提交长输入的代价，收窄到决定缓存命中的条件。开头就分清哪些有公开约定、哪些从源码得出、哪些只能推测。 | 第一屏能否说出读者的难处、短答和适用条件？ |
| [第一节的三种历史与平台约定](https://github.com/WineChord/books/blob/63aa5d8acd933f5d247a6179dc7d4400bbe0d5c7/docs/public/prompt-cache/index.html#L393-L445) | 分开界面所见、磁盘所存和本轮实际输入。先交代外部约定，再解释实现为何这样组织数据。 | 同一个值被谁看见，哪一步才会传给下游？ |
| [第 2.4 节的最小例子与执行步骤](https://github.com/WineChord/books/blob/63aa5d8acd933f5d247a6179dc7d4400bbe0d5c7/docs/public/prompt-cache/index.html#L656-L779) | 先看一组具体消息在处理前后的差别，再沿这组消息解释选择、当次使用、写入与恢复。 | 读者能否在看实现前预测变化，再找到做决定的那一行？ |
| [第四节的对照、失效条件和决策表](https://github.com/WineChord/books/blob/63aa5d8acd933f5d247a6179dc7d4400bbe0d5c7/docs/public/prompt-cache/index.html#L1331-L1469) | 把两条路径放回同一个问题，给出会改变选择的条件。 | 改掉一个条件，读者能否自行判断结果，并知道去哪验证？ |

### 同一个判断，两个视图

假设某导出服务确认入队后才返回编号，后台写完文件才标记可下载。最容易跳过的环节是从“收到编号”直接推到“文件已生成”。

- **项目图解 ②**　“页面显示 42 号，说明导出请求已排进队列。即使后台还没取走任务，你也能看到这个编号。这时文件还没生成。”画出提交方收到编号和后台另行取走任务两条路径。把“可下载”放在写完文件之后。
- **技术视图 ②**　假设入口在 `queue.put(Job(id=42))` 成功后返回 `202` 和编号 42，后台在 `write_file(job)` 成功后才写 `job.status = READY`。在隔离测试中先不启动消费者，提交后预期仍有回执，任务尚未变为可下载。真实文章应链接实际调用点，分清预期与实测。

如果材料只覆盖入队，两幅图都在各自能确认的交接处收住。正文说明还缺什么证据，标题和摘要也只承诺解释提交结果。

## 复读与更新

按[读者验收](review.md)独立试读后，再对照选中的段落或原图。长文抽看开头、最密的一段和结尾。找出第一处仍须读者猜测的因果，补回缺的动作、前后值或条件，再用同一问题试读。范本名称、对照笔记和制作过程留在工作区，不带进正文。不要搬用范文的句子、配图、项目结论或固定章节数。

维护 Skill 时，若同类问题在不同稿件中反复出现，且改法经复读有效，再把它提炼成一条可检验的规则或替换相应范例。更新时保留出处、版本和离线要点。日常写稿不自动修改 Skill，也不把私稿收入范本。

方法参考 Rememorio 的 [article](https://github.com/Rememorio/blog/blob/9e948064afc4aea49f6ad12fb9b5fdffbae963cd/.codex/skills/article/SKILL.md#L13-L38) 与 [image](https://github.com/Rememorio/blog/blob/9e948064afc4aea49f6ad12fb9b5fdffbae963cd/.codex/skills/image/SKILL.md#L13-L124)。
