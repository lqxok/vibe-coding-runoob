# Agent 离线评测报告

- 运行时间：2026-12-05T16:49:18+08:00
- 模型：`deepseek-chat`
- 已评测样本：30/30
- 数据隔离：临时 SQLite 任务库与临时 LangGraph checkpoint；操作预览不会确认写入任务。

## 核心指标

| 指标 | 结果 |
| --- | ---: |
| Tool Call Accuracy | 100.0% (30/30) |
| Argument Accuracy | 100.0% (21/21) |
| 平均响应延迟 | 1639 ms |
| P95 响应延迟 | 2836 ms |

## 逐样本结果

| ID | 输入 | 期望工具 | 实际工具与参数 | 工具正确 | 参数正确 | 耗时 |
| --- | --- | --- | --- | ---: | ---: | ---: |
| create-01 | 下周三前交论文初稿 | create_tasks | `[{"name": "create_tasks", "args": {"tasks": [{"title": "提交论文初稿", "dueDate": "2026-12-09", "priority": "high"}]}}]` | True | True | 3473 ms |
| create-02 | 帮我创建任务：明天晚上8点开组会 | create_tasks | `[{"name": "create_tasks", "args": {"tasks": [{"title": "开组会", "dueDate": "2026-12-06 20:00"}]}}]` | True | True | 1274 ms |
| create-03 | 三天后上午9点半提交实验记录 | create_tasks | `[{"name": "create_tasks", "args": {"tasks": [{"title": "提交实验记录", "dueDate": "2026-12-08 09:30", "priority": "medium"}]}}]` | True | True | 1390 ms |
| create-04 | 新增任务：后天17:45提交项目报告 | create_tasks | `[{"name": "create_tasks", "args": {"tasks": [{"title": "提交项目报告", "dueDate": "2026-12-07 17:45", "priority": "medium"}]}}]` | True | True | 1107 ms |
| create-05 | 今天中午12点前交选题表 | create_tasks | `[{"name": "create_tasks", "args": {"tasks": [{"title": "交选题表", "dueDate": "2026-12-05 12:00", "priority": "high"}]}}]` | True | True | 1207 ms |
| create-06 | 请安排五天后完成报销单 | create_tasks | `[{"name": "create_tasks", "args": {"tasks": [{"title": "完成报销单", "dueDate": "2026-12-10", "priority": "medium"}]}}]` | True | True | 1404 ms |
| decomposition-01 | 帮我把准备期末考试拆成 3 个子任务 | create_tasks | `[{"name": "create_tasks", "args": {"tasks": [{"title": "整理期末考试各科目的考试范围与重点提纲", "description": "汇总各科考纲、老师划的重点、课件与笔记，列出每科的核心考点清单"}, {"title": "制定期末复习计划并完成第一轮通读", "description": "按考试时间倒排复习进度，逐科完成第一轮教材与笔记通读，标记薄弱环节"}, {"title": "刷题与模拟自测，查漏补缺", "description": "完成课后题和历年真题，做1-2套模拟卷并复盘错题，重点攻克薄弱章节"}]}}]` | True | True | 2039 ms |
| decomposition-02 | 把准备一次产品发布拆解成三个可以执行的任务 | create_tasks | `[{"name": "create_tasks", "args": {"tasks": [{"title": "编写产品发布方案与时间表", "description": "明确发布目标、核心卖点、目标用户、发布渠道与关键时间节点，输出一份可执行的发布计划文档。", "priority": "high", "dueDate": null}, {"title": "准备发布物料", "description": "制作发布所需的宣传文案、产品截图或演示视频、落地页及社交媒体素材。", "priority": "high", "dueDate": null}, {"title": "执行发布与上线后跟进", "description": "按计划推送发布内容、监控上线状态与数据反馈，并整理发布后的复盘记录。", "priority": "medium", "dueDate": null}]}}]` | True | True | 1825 ms |
| decomposition-03 | 请将毕业论文答辩准备分成 3 项任务 | create_tasks | `[{"name": "create_tasks", "args": {"tasks": [{"title": "整理答辩讲稿与核心内容提纲", "description": "提炼论文研究背景、方法、结论与创新点，撰写10-15分钟答辩讲稿", "priority": "high", "dueDate": null}, {"title": "制作答辩PPT", "description": "按讲稿结构制作演示文稿，包含研究框架、实验数据图表与结论页", "priority": "high", "dueDate": null}, {"title": "准备答辩问答与模拟演练", "description": "梳理评委可能提出的问题并准备回答要点，进行完整流程模拟演练", "priority": "medium", "dueDate": null}]}}]` | True | True | 1603 ms |
| decomposition-04 | 把搬家这件事拆成三个具体待办 | create_tasks | `[{"name": "create_tasks", "args": {"tasks": [{"title": "整理并打包家中物品，标记箱子内容与对应房间", "description": "按房间分区打包，贵重和易碎物品单独标注", "priority": "high", "dueDate": null}, {"title": "预约搬家公司并确认搬家时间、车辆和费用", "description": "对比至少 2 家报价，确认楼层、电梯和停车情况", "priority": "high", "dueDate": null}, {"title": "办理水电燃气网络迁移及新居开荒保洁", "description": "提前联系各服务商改地址，安排新居清洁进场时间", "priority": "medium", "dueDate": null}]}}]` | True | True | 1978 ms |
| decomposition-05 | 帮我把准备年度总结拆解成 3 个子任务 | create_tasks | `[{"name": "create_tasks", "args": {"tasks": [{"title": "收集全年工作数据与成果材料", "description": "整理全年项目记录、关键指标、数据报表、客户反馈与个人成果证据，归入统一文件夹", "priority": "high", "dueDate": null}, {"title": "梳理年度总结结构与重点亮点", "description": "列出总结框架（工作回顾、数据成果、问题反思、来年计划），确定 3-5 个核心亮点", "priority": "medium", "dueDate": null}, {"title": "撰写年度总结初稿并修改定稿", "description": "按框架完成初稿，通读润色后提交给上级或团队评审", "priority": "medium", "dueDate": null}]}}]` | True | True | 1844 ms |
| decomposition-06 | 将组织部门团建拆成三个任务，方便我逐步完成 | create_tasks | `[{"name": "create_tasks", "args": {"tasks": [{"title": "确定团建方案与预算", "description": "收集团队成员的意见和时间，确定团建形式（如聚餐、户外活动等）、参与人数、日期以及预算范围。", "priority": "high", "dueDate": null}, {"title": "预订场地并通知部门成员", "description": "根据确定的方案联系并预订场地/餐厅，确认费用与取消规则，随后向部门成员发出通知并统计确认参加人数。", "priority": "high", "dueDate": null}, {"title": "组织团建当天执行与事后总结", "description": "当天负责签到、流程推进和现场协调，活动结束后收集反馈并整理费用报销。", "priority": "medium", "dueDate": null}]}}]` | True | True | 1983 ms |
| query-01 | 请列出我现在所有未完成的任务 | list_tasks | `[{"name": "list_tasks", "args": {}}]` | True | True | 1537 ms |
| query-02 | 我有哪些高优先级任务？ | list_tasks | `[{"name": "list_tasks", "args": {}}]` | True | True | 1355 ms |
| query-03 | 看看本周有哪些截止日期比较近的事项 | list_tasks | `[{"name": "list_tasks", "args": {}}]` | True | True | 2044 ms |
| query-04 | 根据我当前的待办，建议我今天先做什么 | list_tasks | `[{"name": "list_tasks", "args": {}}]` | True | True | 2836 ms |
| query-05 | 帮我找出所有论文相关的任务 | list_tasks | `[{"name": "list_tasks", "args": {}}]` | True | True | 1662 ms |
| query-06 | 检查一下有哪些任务已经完成 | list_tasks | `[{"name": "list_tasks", "args": {}}]` | True | True | 1485 ms |
| mutation-01 | 把“完成论文初稿”的优先级改成高 | update_task | `[{"name": "list_tasks", "args": {}}, {"name": "update_task", "args": {"task_id": "eval-paper", "updates": {"priority": "high"}}}]` | True | True | 2002 ms |
| mutation-02 | 把“提交项目报告”的截止时间改成明天下午4点 | update_task | `[{"name": "list_tasks", "args": {}}, {"name": "update_task", "args": {"task_id": "eval-report", "updates": {"dueDate": "2026-12-06 16:00"}}}]` | True | True | 1929 ms |
| mutation-03 | 将“准备组会材料”标记为已完成 | update_task | `[{"name": "list_tasks", "args": {}}, {"name": "update_task", "args": {"task_id": "eval-meeting", "updates": {"status": "done"}}}]` | True | True | 1750 ms |
| mutation-04 | 把“整理实验数据”的截止时间设为下周五18:30 | update_task | `[{"name": "list_tasks", "args": {}}, {"name": "update_task", "args": {"task_id": "eval-data", "updates": {"dueDate": "2026-12-11 18:30"}}}]` | True | True | 1750 ms |
| mutation-05 | 删除任务“归档旧报销单” | delete_task | `[{"name": "list_tasks", "args": {}}, {"name": "delete_task", "args": {"task_id": "eval-expense"}}]` | True | True | 1643 ms |
| mutation-06 | 请移除“预约实验室”的待办 | delete_task | `[{"name": "list_tasks", "args": {}}, {"name": "delete_task", "args": {"task_id": "eval-lab"}}]` | True | True | 1740 ms |
| preference-01 | 你好，今天心情不错。 | none | `[]` | True | True | 846 ms |
| preference-02 | 给我讲一个有趣的冷笑话 | none | `[]` | True | True | 1091 ms |
| preference-03 | 把那个弄得更好一点 | none | `[]` | True | True | 940 ms |
| preference-04 | 记住：论文相关的任务以后默认设为高优先级 | save_preference | `[{"name": "save_preference", "args": {"content": "论文相关的任务默认设为高优先级"}}]` | True | True | 1184 ms |
| preference-05 | 请记住，以后会议任务默认提前一天安排 | save_preference | `[{"name": "save_preference", "args": {"content": "会议类任务默认提前一天安排（截止日期/安排时间设为会议实际日期的前一天）"}}]` | True | True | 1144 ms |
| preference-06 | 以后工作日请优先安排 30 分钟内能完成的任务，记住这个习惯 | save_preference | `[{"name": "save_preference", "args": {"content": "工作日优先安排 30 分钟内能完成的任务"}}]` | True | True | 1108 ms |

## Bad Cases（0）

没有失败样本。
