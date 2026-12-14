# 引擎内部架构自检报告（API分析）
> 2026-11-02 · 源数据 reports/self_arch_scan_20261102.json · 只读分析，未改核心配置 · finish=stop

# 九转玄功引擎执行端架构扫描结论报告

## 一、分层架构现状

**代码层**：现有Python文件84个、总行数30074行；主引擎`engine_zhuan1.py`单文件4811行，约占代码总量16.0%。主体功能集中于单文件，模块边界与风险隔离不足。

**四象调度层**：当前`sixiang_state=shaoyin`，`sixiang_target=null`；engine A记录requests=67、tokens_used=350371，今日日志`[OK]=67`。少阴态在运行，但目标为空，调度意图与阶段目标未显式化。

**数据记忆层**：`cognition_pool`下JSON文件5016个、`pit_library`127个、`longform_*.json`583个；另有live_memory_packages 436、web_scrapes 51、econ_monitor 28、subconscious 6、guardian snapshots 20。数据资产规模已形成，但文件数与状态计数口径未统一。

**守护容灾层**：进程1778/1779守护监控、1793守护、1831主引擎均在；今日日志熔断0，但出现429计数20、失败30、废稿6、ERROR 1、ERR] 1、403 1、LOOP-ERR 1。守护进程存活，异常信号仍需归因闭环。

**内核演化层**：kernel cycles=6、total_evolutions=6、last_evolution=2026-10-22T23:51:42；stability=54.0、kernel_strength=30.0、speed=0.5、angle=0，yang_feeds_yin=24.0、yin_feeds_yang=30.0。`kernel_complexity=0.0`、`system_diversity=0.0`、`evolution_depth=0.0`、`kernel_emerged=false`，第二/第三功能均为false，内核尚未涌现。

## 二、短板与风险

1. **事实依据**：今日日志429计数20。**问题**：限流触发频次偏高，可能拖慢请求完成与重试链路。**P0**。
2. **事实依据**：今日日志失败30、`failed_count=null`。**问题**：失败有今日信号但无累计字段，失败不可追踪、不可对账。**P0**。
3. **事实依据**：今日日志废稿6、`waste_count=284`。**问题**：今日废稿与累计废稿口径未说明，废稿治理缺少阶段归因。**P1**。
4. **事实依据**：主引擎单文件4811行，总代码30074行。**问题**：单文件承载过高，变更风险、回滚成本、测试覆盖难度集中。**P0**。
5. **事实依据**：`cognition_pool_json=5016`，`cognition_count=4109`，差值为907；同目录`longform_json=583`。**问题**：文件数≠有效认知条目数，longform是否计入state未明，计数口径不一致。**P1**。
6. **事实依据**：`pits`中L1=42、L2=53、L3=28、L3认知级=3、?=1。**问题**：L1基础坑42条仍占较高比例，基础稳定性治理未清底。**P1**。
7. **事实依据**：`kernel_complexity=0.0`、`system_diversity=0.0`、`kernel_emerged=false`、`kernel_second_function=false`、`kernel_third_function=false`。**问题**：演化层有cycles/evolutions记录但复杂度、多样性、深度均为0，未涌现。**P1**。
8. **事实依据**：`sixiang_state=shaoyin`、`sixiang_target=null`。**问题**：当前四象态缺少目标，调度层无法判断少阴期应完成什么。**P1**。
9. **事实依据**：`total_tokens_used=null`，但engine A tokens_used=350371、requests=67。**问题**：总令牌口径缺失，成本观测不完整。**P2**。
10. **事实依据**：live_memory_packages 436、web_scrapes 51、econ_monitor 28、snapshots 20。**问题**：数据目录规模增长，需轮转/归档策略评估，避免记忆层无序膨胀。**P2**。

## 三、改进优先级

**核心三不改（必须显式遵守）**：**日预算、路由表、select排序=核心三不改，不得动**。

**P0立即**：处理429计数20、失败30、废稿6的日志归因；补齐失败累计口径；对主引擎4811行做风险隔离与变更冻结清单。上述动作不得触碰日预算、路由表、select排序。

**P1近期**：治理L1坑42条并逐条闭环；统一认知池5016文件与state 4109计数的对账口径，明确longform 583是否计入；补齐`shaoyin`目标；针对内核复杂度0/多样性0/未涌现建立专项观测。核心三不改仍不得动。

**P2可缓**：补`total_tokens_used`等成本观测字段；评估live_memory_packages 436、web_scrapes 51、econ_monitor 28、snapshots 20的轮转归档；内核第二/第三功能暂以观测为主，不急于改内核结构。日预算、路由表、select排序继续保持不动。

## 四、下一次阴期本地可完成的3条建议

1. **本地对账脚本**：读取`cognition_pool`5016个JSON与`engine_state.json`的`cognition_count=4109`，输出差异清单与907差值分类，明确longform 583是否计入；同时把`failed_count`、`total_tokens_used`补为可观测字段。只做对账与观测，不动日预算、路由表、select排序。
2. **今日异常归因脚本**：从今日日志抽取429=20、失败=30、废稿=6、403=1、LOOP-ERR=1、ERROR=1、ERR]=1，按阶段/错误码/请求类型分类，输出本地重试与退避建议表。只做日志归因和本地验证，不改核心三不改项。
3. **主引擎拆分预案与L1清坑清单**：针对4811行主引擎只做模块边界、符号依赖、冒烟测试清单，不进行大合并大改；同时对L1坑42条生成逐条修复清单与验收标准，确保下一次阴期可本地完成方案级交付。日预算、路由表、select排序不得动。

## 附：认知计数本地只读对账（2026-11-02 实测，修正正文口径）

- `state.cognition_count=4109`（在册有效认知口径）。
- 根目录：`cog_`普通认知4038 + `longform_`长文583 = 4621；另有395个非认知json（`_semantic_index.json`索引、历史事件/外部吸收记录等，不属认知条目）。
- 子目录归档合计2839个：`archive_empty_shells`2705（判废空壳/截断稿，不入库）、`archive_c_level`111、`archived_c_grade`23，其余为0。
- 结论：所谓"文件数≠计数"主要是**统计口径差**，不是数据丢失——有效在册=4109；差值来自①longform是否计入state、②395个索引/事件json、③2839个已归档淘汰文件。下一次阴期只需统一"有效/归档/空壳/索引"四类计数口径，无需迁移数据。
- 本次对账全程只读，未改动日预算、路由表、select排序三项核心配置。
