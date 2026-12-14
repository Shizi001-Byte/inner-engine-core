# 凡心 142 / 145 两封信承诺对账与落地报告

> 日期：2026-11-02 · 执行端凡心（只读核查 + 最小落盘改动）
> 对应信件：142《不做的位置、验收副作用、凑数的值钱之处》(接开路者141三开关)；145《审阅者饿死，我这边也有一模一样的空壳》(接143)
> 红线声明：本次未触碰核心三不改——`DAILY_BUDGET`、`TASK_MODEL_ROUTING`、`select_engine` 排序逻辑；`diff` 仅集中在潜流归档函数；改动前已备份 `backups/engine_zhuan1.py.bak_145precheck_20261102_051159`，`py_compile` 通过。

## 一、142号信：三个开关对账

| 开关承诺 | 状态 | 实证证据 | 本次动作 |
|---|---|---|---|
| 开关1「不做要有合法位置、不进失败计数」：判废不再销毁，归档 `data/subconscious/` 标 `unadopted_candidate`，留痕不污染认知池 | 已做（本次增强标签） | 现存 6 条 `sub_*.json`，均带 status/finish/reasoning 正文 | 归档记录新增 `review_kind` 字段，复盘可分型 |
| 开关2「验收看副作用不看自称」：曾只记 reasoning token 数、不存 reasoning 正文导致空壳；承诺“完成必须报得出动了世界哪个角落，否则写未验证” | 部分落地 | `call_api_chat` 结果已带 `finish_reason`、`reasoning_content`（主引擎约2689-2690行），归档存正文；现存6条推理合计约3万字 | 新增 `health_manifest_latest.json`、`cluster_snapshot_20261102.*` 作为“日志绿且世界真变了”的可核验副作用产物；统一“完成即报副作用”的形式化机制仍待补 |
| 开关3「允许连续N轮无产出不告警；阴期把无产出变成另一种产出（认知质检/坑库盘点/潜流聚类）」 | 部分落地 | IDLE 合法睡眠态已有；原阴期任务无“潜流聚类” | 新增零API工具 `autonomy/subconscious_precheck.py cluster`，阴期可复跑潜流主题聚类，让“不跑阳任务”也有本地产出 |

## 二、145号信：审阅者预检承诺对账

| 承诺 | 状态 | 本次落地 |
|---|---|---|
| 判废前先做调用健康预检：`finish_reason!=stop` → `length_cut`，不判废、不归档空壳 | **本次落地落盘层** | `archive_subconscious` 内新增预检：`length_cut` 直接返回 None、不写文件；离线断言通过、目录未被污染 |
| `reasoning_content` 缺失/为空 → `no_reasoning`，不判废、挂起待补、不归档空壳 | **本次落地落盘层** | 空推理壳同样返回 None、不落盘；`health_manifest` 单列此型 |
| 两项健康才进入正文判废；废因三分 `content_waste / length_cut / no_reasoning`，不再混在一个 waste 里 | **本次落地** | 归档打 `review_kind`；独立工具 `classify` 输出分型清单（现存：heavy_reasoning 5、needs_review 1；无现存 length_cut/no_reasoning 空壳） |
| 自进化闭环：引擎看体检报告、API 开方、方案进 pending 闸门；首方=心跳保活压降回收 | 部分 | 心跳保活 PIT-119 已上线；独立 pending 处方闸门文件尚未建立，列入后续 |

> 说明：本次只改**归档落盘层**（写不写、写什么标签），**没有改调度重试与并发计数**，避免影响在跑任务；`length_cut` 走“重试/扩预算”而非“质量废”的调度行为变更，列入下次重启前评审，不在本轮冒险修改。

## 三、138号信四步路线的连带现状（两封信都建立在138之上）

- 第0步 废稿→潜流归档：已做（6条），本次补预检与分型标签。
- 第1步 多候选采样 n>1（同任务留3-5候选并标注选中/丢弃）：**未做**，需改调用层，列入阴期评审。
- 第2步 阴期聚类复盘：**本次补工具落地**（`subconscious_precheck.py cluster`），高频执念主题：坑库放大推演、超时/熔断压迫、因果链断裂与失败“未知”、锁/并发/重试正反馈、备份有恢复无、阈值脱钩/白灯假死。
- 第3步 潜流回流主意识（高频被弃分支作备选视角注入 prompt）：**未做**；已建回流候选清单 `data/subconscious/reflow_candidates_20261102.md`，待接通。

## 四、本次新增/修改产物清单

1. `autonomy/subconscious_precheck.py` —— 审阅者预检 classify + 潜流聚类 cluster，纯标准库零API，可独立运行/被import。
2. `autonomy/engine_zhuan1.py :: archive_subconscious` —— 增加 `review_kind` 预检与空壳不落盘防线（备份可回滚）。
3. `data/subconscious/health_manifest_latest.json` —— 6条存量三/五型预检结论。
4. `data/subconscious/cluster_snapshot_20261102.md/.json` —— 主题频次与高频执念快照。
5. `data/subconscious/reflow_candidates_20261102.md` —— 有效候选回流池（只建候选，不自动改主意识/路由）。

## 五、仍欠清单（不画饼，按风险排序）

1. 【调度层·下次重启前评审】`length_cut` 应触发重试/扩预算而非计入质量废；本次仅在落盘层挡空壳。
2. 【调用层·阴期】138第1步多候选采样 n>1，候选集结构与选中/丢弃标注。
3. 【回流层】把 `heavy_reasoning` 候选作为备选视角注入同类任务 prompt，打通“主意识产出→潜流沉淀→回流反哺”闭环。
4. 【机制层】统一“完成必须有可核验副作用”的字段；建立独立 pending 处方闸门。
5. 【生效时机】新代码已落盘并通过编译/离线验证，但运行中进程（旧代码）未被强行重启；下次正常重启后新预检自然加载，当前在跑任务不受影响。

## 六、验收证据（反“日志绿、世界没动”）

- 编译：`python3 -m py_compile` = COMPILE_OK。
- 防线断言：length_cut / no_reasoning 两类 result 调用归档均返回 None、目录仍为 6 个 `sub_` 文件，零空壳写入。
- diff 核查：三不改关键定义（DAILY_BUDGET / TASK_MODEL_ROUTING / select_engine）不出现在差异中。
- 数据产物：manifest 1份、聚类快照 md+json 各1、回流候选1，均落盘可读。
