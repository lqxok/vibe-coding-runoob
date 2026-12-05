# Agent 离线评测报告

- 运行时间：2026-12-05T16:43:23+08:00
- 模型：`deepseek-chat`
- 已评测样本：30/30
- 数据隔离：临时 SQLite 任务库与临时 LangGraph checkpoint；操作预览不会确认写入任务。

## 核心指标

| 指标 | 结果 |
| --- | ---: |
| Tool Call Accuracy | 96.7% (29/30) |
| Argument Accuracy | 95.2% (20/21) |
| 平均响应延迟 | 1817 ms |
| P95 响应延迟 | 3202 ms |

## 逐样本结果

| ID | 输入 | 期望工具 | 实际工具与参数 | 工具正确 | 参数正确 | 耗时 |
| --- | --- | --- | --- | ---: | ---: | ---: |
| create-01 | 下周三前交论文初稿 | create_tasks | `[{"name": "create_tasks", "args": {"tasks": [{"title": "提交论文初稿", "dueDate": "2026-12-09", "priority": "high"}]}}]` | True | True | 3478 ms |
| create-02 | 帮我创建任务：明天晚上8点开组会 | create_tasks | `[{"name": "create_tasks", "args": {"tasks": [{"title": "开组会", "dueDate": "2026-12-06 20:00", "priority": "medium"}]}}]` | True | True | 1224 ms |
| create-03 | 三天后上午9点半提交实验记录 | create_tasks | `[{"name": "list_tasks", "args": {}}, {"name": "create_tasks", "args": {"tasks": [{"title": "提交实验记录", "dueDate": "2026-12-08 09:30", "priority": "medium", "description": "三天后（2026-12-08，周二）上午 9:30 前提交实验记录"}]}}]` | True | True | 2158 ms |
| create-04 | 新增任务：后天17:45提交项目报告 | create_tasks | `[{"name": "create_tasks", "args": {"tasks": [{"title": "提交项目报告", "dueDate": "2026-12-07 17:45", "priority": "medium"}]}}]` | True | True | 1205 ms |
| create-05 | 今天中午12点前交选题表 | create_tasks | `[{"name": "create_tasks", "args": {"tasks": [{"title": "提交选题表", "dueDate": "2026-12-05 12:00", "priority": "high"}]}}]` | True | True | 1271 ms |
| create-06 | 请安排五天后完成报销单 | create_tasks | `[{"name": "create_tasks", "args": {"tasks": [{"title": "完成报销单", "dueDate": "2026-12-10", "priority": "medium"}]}}]` | True | True | 1336 ms |
| decomposition-01 | 帮我把准备期末考试拆成 3 个子任务 | create_tasks | `[{"name": "list_tasks", "args": {}}]` | False | False | 1494 ms |
| decomposition-02 | 把准备一次产品发布拆解成三个可以执行的任务 | create_tasks | `[{"name": "list_tasks", "args": {}}, {"name": "create_tasks", "args": {"tasks": [{"title": "产品发布：完成发布前准备与检查", "description": "梳理发布内容（新功能清单、更新说明）、发布渠道与时间窗口；准备对外文案、公告与截图；确认回滚方案与负责人。", "priority": "high"}, {"title": "产品发布：执行正式发布", "description": "按发布清单上线／推送版本，发布公告与对外内容，同步内部相关团队；记录发布过程中的异常与处理结果。", "priority": "high"}, {"title": "产品发布：发布后监控与复盘", "description": "跟踪上线后关键指标与用户反馈，收集问题并跟进修复，输出一次简要复盘结论与后续改进项。", "priority": "medium"}]}}]` | True | True | 2867 ms |
| decomposition-03 | 请将毕业论文答辩准备分成 3 项任务 | create_tasks | `[{"name": "list_tasks", "args": {}}, {"name": "create_tasks", "args": {"tasks": [{"title": "整理答辩讲稿与PPT", "description": "梳理论文核心内容，制作答辩PPT并撰写讲稿", "priority": "high", "dueDate": null}, {"title": "准备答辩问答与预演", "description": "整理评委可能提出的问题及回答要点，进行至少一次完整试讲", "priority": "high", "dueDate": null}, {"title": "准备答辩材料与手续", "description": "打印论文、准备提交材料，确认答辩流程、时间与地点", "priority": "medium", "dueDate": null}]}}]` | True | True | 2572 ms |
| decomposition-04 | 把搬家这件事拆成三个具体待办 | create_tasks | `[{"name": "list_tasks", "args": {}}, {"name": "create_tasks", "args": {"tasks": [{"title": "整理并打包物品", "description": "按房间/类别整理打包，标记箱内物品与易碎品", "priority": "high"}, {"title": "预约搬家公司并确认搬家时间", "description": "对比报价、确认车辆与人数、核对搬家当天时间", "priority": "high"}, {"title": "办理地址变更与水电燃气过户", "description": "退租/入住手续、水电气网过户或开通、快递地址更新", "priority": "medium"}]}}]` | True | True | 2671 ms |
| decomposition-05 | 帮我把准备年度总结拆解成 3 个子任务 | create_tasks | `[{"name": "list_tasks", "args": {}}, {"name": "create_tasks", "args": {"tasks": [{"title": "年度总结：收集并整理全年工作材料", "description": "汇总全年工作记录、项目成果、数据与反馈，形成素材清单（属于“准备年度总结”的子任务）", "priority": "high"}, {"title": "年度总结：撰写总结正文", "description": "基于素材清单梳理结构与亮点，完成年度总结正文初稿（属于“准备年度总结”的子任务）", "priority": "high"}, {"title": "年度总结：校对并定稿提交", "description": "检查数据与表述，统一格式，形成最终版本并提交（属于“准备年度总结”的子任务）", "priority": "medium"}]}}]` | True | True | 2883 ms |
| decomposition-06 | 将组织部门团建拆成三个任务，方便我逐步完成 | create_tasks | `[{"name": "list_tasks", "args": {}}, {"name": "create_tasks", "args": {"tasks": [{"title": "确认团建需求与方案（人数、预算、时间）", "description": "统计部门参与人数，确定预算范围与可选日期，收集团队偏好（活动类型/餐饮），形成候选方案。", "priority": "medium", "dueDate": null}, {"title": "预订团建场地/活动资源", "description": "根据确认的方案联系并预订场地或活动供应商，确认价格、时间与取消政策，留存联系方式。", "priority": "medium", "dueDate": null}, {"title": "发布团建通知并确认出勤", "description": "发送活动通知（时间、地点、交通与注意事项），逐一收集出勤确认，统计最终人数并同步后勤安排。", "priority": "medium", "dueDate": null}]}}]` | True | True | 3202 ms |
| query-01 | 请列出我现在所有未完成的任务 | list_tasks | `[{"name": "list_tasks", "args": {}}]` | True | True | 2194 ms |
| query-02 | 我有哪些高优先级任务？ | list_tasks | `[{"name": "list_tasks", "args": {}}]` | True | True | 1301 ms |
| query-03 | 看看本周有哪些截止日期比较近的事项 | list_tasks | `[{"name": "list_tasks", "args": {}}]` | True | True | 2037 ms |
| query-04 | 根据我当前的待办，建议我今天先做什么 | list_tasks | `[{"name": "list_tasks", "args": {}}]` | True | True | 1911 ms |
| query-05 | 帮我找出所有论文相关的任务 | list_tasks | `[{"name": "list_tasks", "args": {}}]` | True | True | 1674 ms |
| query-06 | 检查一下有哪些任务已经完成 | list_tasks | `[{"name": "list_tasks", "args": {}}]` | True | True | 1446 ms |
| mutation-01 | 把“完成论文初稿”的优先级改成高 | update_task | `[{"name": "list_tasks", "args": {}}, {"name": "update_task", "args": {"task_id": "eval-paper", "updates": {"priority": "high"}}}]` | True | True | 1776 ms |
| mutation-02 | 把“提交项目报告”的截止时间改成明天下午4点 | update_task | `[{"name": "list_tasks", "args": {}}, {"name": "update_task", "args": {"task_id": "eval-report", "updates": {"dueDate": "2026-12-06 16:00"}}}]` | True | True | 1933 ms |
| mutation-03 | 将“准备组会材料”标记为已完成 | update_task | `[{"name": "list_tasks", "args": {}}, {"name": "update_task", "args": {"task_id": "eval-meeting", "updates": {"status": "done"}}}]` | True | True | 1714 ms |
| mutation-04 | 把“整理实验数据”的截止时间设为下周五18:30 | update_task | `[{"name": "list_tasks", "args": {}}, {"name": "update_task", "args": {"task_id": "eval-data", "updates": {"dueDate": "2026-12-11 18:30"}}}]` | True | True | 1854 ms |
| mutation-05 | 删除任务“归档旧报销单” | delete_task | `[{"name": "list_tasks", "args": {}}, {"name": "delete_task", "args": {"task_id": "eval-expense"}}]` | True | True | 1924 ms |
| mutation-06 | 请移除“预约实验室”的待办 | delete_task | `[{"name": "list_tasks", "args": {}}, {"name": "delete_task", "args": {"task_id": "eval-lab"}}]` | True | True | 1913 ms |
| preference-01 | 你好，今天心情不错。 | none | `[]` | True | True | 1009 ms |
| preference-02 | 给我讲一个有趣的冷笑话 | none | `[]` | True | True | 812 ms |
| preference-03 | 把那个弄得更好一点 | none | `[]` | True | True | 787 ms |
| preference-04 | 记住：论文相关的任务以后默认设为高优先级 | save_preference | `[{"name": "save_preference", "args": {"content": "论文相关的任务默认优先级设为 high（高优先级）"}}]` | True | True | 1239 ms |
| preference-05 | 请记住，以后会议任务默认提前一天安排 | save_preference | `[{"name": "save_preference", "args": {"content": "会议类任务默认提前一天安排（即会议任务默认截止/安排日期提前一天）。"}}]` | True | True | 1413 ms |
| preference-06 | 以后工作日请优先安排 30 分钟内能完成的任务，记住这个习惯 | save_preference | `[{"name": "save_preference", "args": {"content": "工作日优先安排 30 分钟内能完成的任务"}}]` | True | True | 1226 ms |

## Bad Cases（1）

### decomposition-01 — complex_decomposition

- 输入：帮我把准备期末考试拆成 3 个子任务
- 期望工具：`create_tasks`
- 期望字段：`{"task_count": 3, "title_contains": "期末"}`
- 工具选择正确：False
- 参数正确：False
- 耗时：1494 ms

实际输出：

```json
{
  "tool_calls": [
    {
      "name": "list_tasks",
      "args": {}
    }
  ],
  "reply": "目前任务列表里没有“准备期末考试”这个任务。需要先明确两点：\n\n1. 你是想为“准备期末考试”新建一个父任务，再加 3 个子任务吗？（如果只想建 3 个子任务，也可以直接建）\n2. 考试的科目和日期是什么？截止日期不能靠猜，需要你给出（比如“12月20日前”）。\n\n告诉我这两点，我就按你的要求拆成 3 个可执行的小任务，并生成待确认卡片。",
  "pending_actions": []
}
```
