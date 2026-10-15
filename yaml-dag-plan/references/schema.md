# 通用任务DAG字段约定

这是面向agent交接的通用格式，不是Airflow、GitHub Actions或其他调度器的原生配置。保留现有项目兼容字段，必要时增加schema_version；不要把未知字段说成调度器已支持的功能。

## 顶层

| 字段 | 内容 |
| --- | --- |
| schema_version | 字符串版本号 |
| dag_id | 本方案的稳定标识 |
| scope | 当前范围；字符串或含included/deferred的映射 |
| execution | 并行资源上限、输出隔离、状态规则、共同文件写入者；均为方案约定 |
| inputs | 已核验的数据/对象/元数据及路径；每项可写来源、版本、hash和独立单位 |
| parameters | 共享参数及历史/新增建议的来源，未决参数须在关联或执行前锁定 |
| methods | 可复用方法映射，值为含步骤/算法/模型等详细内容的对象 |
| tasks | 非空任务列表 |
| parallel_groups | 组名到members列表的映射；是候选说明，依赖仍由needs决定 |
| method_sources | 需要时附原始研究、官方文档、算法开源来源及版本 |

repository、branch、baseline_commit仅在项目存在这些信息时加入。技术依赖与真实数据来源分别记录；不从示例编造项目版本或数据。

## 每个任务

| 字段 | 内容 |
| --- | --- |
| id | 全图唯一的字符串，建议小写下划线 |
| needs | 前置任务id列表；根节点为[] |
| inputs 或 data | 该任务具体输入路径/输入项/前置产物；后者使用“节点id.产物”便于追溯 |
| methods | 顶层共享方法名称列表；引用必须存在 |
| steps | 本任务详细执行步骤；不能只写任务标题 |
| method | 可选的任务专属结构化方法，替代或补充methods/steps |
| parameters | 本任务参数，注明与顶层参数的合并或替代关系 |
| outputs | 非空产物列表，含文件名或路径、内容和用途 |
| acceptance | 可检验条件；字符串、列表或对象均可 |
| on_insufficient_data | 缺数据时哪些产物仍需写出、什么可跳过、下游如何处理 |
| resources | 必写性能配额：allocation_mode、cpu_threads、memory_gb、gpu_count；按需补gpu_memory_gb/io_priority |
| logging | 必写phase_tracking: true和任务stdout_stderr路径，继承顶层性能与常规日志策略 |

每项需要methods、steps、method之一给出实际方法。只有引用共享方法的节点仍要明确输入与本节点的估计目标或对比。示例流程可用steps描述审计/汇总节点；不能为了填字段给这些节点虚构统计模型。

## 必写的设备资源调度声明

每次生成YAML都必须包含`execution.resource_policy`和每项任务的`resources`。方案编写agent只声明规则，不提供或询问设备信息；接收并运行YAML的execution_agent自行探测真实执行机器、容器或调度器配额，并在用户硬上限内统筹并发/任务配额与运行负载。执行端如有子agent，由执行端主agent协调；设备与配额不由方案编写端批准。未指定的性能配额和max_parallel默认auto，执行前由执行端确定；不能按编写端机器配置填值。

```yaml
execution:
  max_parallel: "auto"
  resource_policy:
    allow_executor_adjustment: true
    allocator: "execution_agent"
    planning_device_info_required: false
    device_probe_owner: "execution_agent"
    device_probe: "执行agent在运行/派发前自行核查真实设备及容器/调度器限制，记录可用资源"
    budget_rule: "按实时可用资源和任务峰值预留余量；并发资源总和不超过可用预算或用户硬上限"
    adjustable_fields: [max_parallel, cpu_threads, memory_gb, gpu_count, gpu_memory_gb, io_priority]
    change_log: "build/logs/resource_allocations.jsonl"
tasks:
  - id: example_task
    resources:
      allocation_mode: "adaptive"
      cpu_threads: "auto"
      memory_gb: "auto"
      gpu_count: 0
      io_priority: "normal"
```

上述片段仅展示资源字段，不是完整DAG。max_parallel通常auto，用户明确上限才写正整数；cpu_threads为正整数或auto；memory_gb为正数或auto；gpu_count为非负整数或auto，CPU任务明确0；gpu_memory_gb按需要写非负数或auto。allocation_mode通常adaptive；用户明确固定配额时可写fixed，执行agent仍可调整其他任务。编写端无需设备信息即可生成完整、可校验的YAML。

执行agent在运行时记录设备探测结果、任务ID、实际配额、变更前后值和原因；调整同步到线程/worker配置。在已有硬限制的容器/调度器内工作，不自行改动系统配额或设备配置。CPU线程预算须计入任务内部多进程/BLAS等嵌套并行。配额是计划，未实际施加限制不能声称已硬限流；运行中需要变更时按执行器能力安全应用。方法、数据入组和随机参数不随性能调整改变。

旧YAML缺少这些声明时需补齐，才能通过最新版校验；历史校验结果不等于符合新增约定。

## 必写的运行及性能日志

顶层必须有`execution.logging`，owner为execution_agent，enabled为true，granularity为task_and_phase。执行agent负责确保各执行节点采集，汇总可委托工具完成；声明日志策略不等于已有日志或监控工具。生成方案时写路径/采集要求，真正运行时才填观测数据，不能编造性能记录。

```yaml
execution:
  logging:
    enabled: true
    owner: "execution_agent"
    granularity: "task_and_phase"
    output_dir: "build/logs/{run_id}/"
    summary_file: "build/logs/{run_id}/task_performance_summary.csv"
    performance_metrics:
      - run_id
      - task_id
      - phase_id
      - attempt
      - status
      - started_at
      - ended_at
      - wall_seconds
      - cpu_seconds
      - cpu_utilization_avg_percent
      - peak_rss_bytes
      - io_read_bytes
      - io_write_bytes
      - gpu_utilization_avg_percent
      - peak_gpu_memory_bytes
      - allocated_resources
      - device_id
      - measurement_method
      - unavailable_reason
    unavailable_metrics: "填null并记录不适用、工具/权限限制或归属不清等原因，不填虚假0"
    routine_events: [invocation, inputs_versions_parameters, progress, stdout_stderr, warnings_errors, retries_checkpoints_cache, artifacts_status]
tasks:
  - id: example_task
    logging:
      phase_tracking: true
      stdout_stderr: "build/logs/{run_id}/example_task/{attempt}/stdout_stderr.log"
```

这是字段片段，不是完整DAG。performance_metrics列出的指标是必需记录字段，可以不可采集但不能省略未知原因；需要时增加queued_at/queue_wait_seconds、CPU峰值、吞吐率、采样间隔或phase_records路径。运行阶段应对应任务steps或预先命名的可识别段，记录phase_id和阶段边界，不能只写整次流程一个总时长。

- 时间：起止时间使用带时区ISO时间，wall_seconds用单调计时器度量实际执行；排队等待另列。缓存命中标cached，记录本次读取成本，不能把旧运行成本冒充本次；重试单独attempt，失败/取消仍保留已采集指标。
- CPU/内存/I/O：优先进程树或任务cgroup/调度器统计，记采集范围和单位。cpu_seconds包括可可靠归属的子进程；平均CPU百分比说明是单核100%还是整机基准；peak_rss_bytes报告采样/计量口径。I/O区分进程逻辑读写与实际存储设备读写，无法获取时null。
- GPU：仅在任务实际使用GPU时采集，注明进程级/设备级范围。共享GPU设备利用率无法分配到任务时不能直接作为任务消耗；填null/归属限制并可附整机背景。CPU任务也保留字段，值null并标not_applicable。统一内存设备需说明内存口径，避免CPU/GPU重复计账。
- 收尾：各任务独立写原始日志/阶段记录，执行agent持续汇总并生成CSV或TSV性能表，包含设备、输入规模、版本/hash、并发背景和实际配额，供后续调整参考。并行任务/阶段时长不可直接相加作为工作流总耗时；粗采样可能漏峰值，注明采集方法/采样间隔。
- 常规日志：按需写执行入口/脱敏命令、输入位置/hash、软件/规则版本、参数/seed、进度里程碑、stdout/stderr、警告、错误堆栈/退出码、重试/续跑/缓存命中、排除/不足/决策理由和产物位置。INFO为通常事件，WARNING/ERROR保留，DEBUG按需要开启；不强制记录每个细胞或每行原始数据。敏感凭据不落日志。

### 常规代码日志的复现与有效性字段

按任务类型记录，分别纳入inputs_versions_parameters、progress、warnings_errors或artifacts_status事件，不需要每行重复整份环境信息：

- 运行入口：实际命令或脚本路径、工作目录、执行机器/容器、运行软件版本；代码commit/branch、脚本hash，未提交改动存在时保存差异指纹或复现快照路径，commit不能代替未提交代码记录。
- 实际配置：生效参数、默认值展开后的重要选项、配置hash、seed/随机数设置、实际线程/worker/设备、采样次数和输入规模。若实际值不同于方案，写变更原因，不只记录初始配置。
- 数据流：各阶段输入/输出行列数、细胞/样本/独立供者数、分组/配对数、缺失/重复/过滤人数及原因；映射和基因集合覆盖、使用的数据层、归一化和分析集版本。数量变化应可追溯，避免日志分母与结果不一致。
- 有效性：重要断言、设计矩阵维度/秩/对比、拟合收敛、常量/NA/Inf、重采样成功/失败次数、质量阈值及检查结果。只在相关分析任务记录统计细节；EXIT=0不代替方法/产物有效性检查。
- 异常与续跑：失败phase、异常类型/堆栈、退出码或已确认的终止信号、重试原因/次数、最后完成阶段/checkpoint和重跑入口；OOM/超时等原因只在有证据时写明，不猜测。每次失败保留已产生的日志。
- 产物验收：实际输出路径、存在性、文件大小/hash、统计表行数或结果对象结构、主要QC/效应/精度摘要与明确限制；由执行agent形成产物索引。日志不替代全量统计结果和报告，也不将暂无结果填成成功。

## 分析方法细化

按任务适用性写清以下信息；不是每项都要有全部字段。

- 输入：原始计数/归一化值/图像/元数据，分析集和纳入排除规则。
- 准备：过滤、映射、归一化、缺失处理、技术重复合并。
- 算法：具体方法、实现/软件版本、关键参数、目标变量和对比。
- 统计：独立重复单位、模型公式、协变量、效应量、CI、检验与FDR家族。
- 随机过程：seed、次数、抽样单位、是否放回；技术重采样不冒充生物重复。
- 诊断：覆盖、平衡、设计满秩、混杂/共线性、敏感性与无效统计处理。
- 产物：全量表、名单/设计矩阵、图、日志和不可估计理由；不只输出显著结果。

没有确定算法时建立“选择/锁定方法”节点，写候选方法的选择依据与产物，使下游依赖该决定；不要默默留待执行agent按显著性选择。

## DAG约束

- id唯一，needs无重复/自依赖/未知节点，全图无环。
- 读取前置产物的节点须直接或间接依赖其生产者。
- 并行组内任意两项不存在祖先关系；可并行不代表需要同时运行。
- 输出目录按任务隔离；共享文件指定唯一汇总写入者。
- limited只代表数据限制；failed不能当作科学阴性或任务成功。
- 用户暂缓内容不进入活动任务；如果保留disabled节点，须显式写enabled: false且活动节点不得依赖它。
- 结构校验不证明方法正确、数据真实、任务已执行或调度器兼容。
