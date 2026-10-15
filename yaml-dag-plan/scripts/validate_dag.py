#!/usr/bin/env python3
"""Read-only checks for an agent-facing YAML DAG; requires PyYAML."""
import argparse
import json
import math
import re
import sys
from pathlib import Path

try:
    import yaml
except ImportError:
    raise SystemExit("缺少PyYAML；请在已授权的Python环境中安装，或使用含PyYAML的环境。")


class UniqueLoader(yaml.SafeLoader):
    pass


def unique_mapping(loader, node, deep=False):
    result = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)
        if key in result:
            raise ValueError(f"重复YAML key：{key}")
        result[key] = loader.construct_object(value_node, deep=deep)
    return result


UniqueLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, unique_mapping)

PERFORMANCE_FIELDS = {
    "run_id", "task_id", "phase_id", "attempt", "status", "started_at", "ended_at",
    "wall_seconds", "cpu_seconds", "cpu_utilization_avg_percent", "peak_rss_bytes",
    "io_read_bytes", "io_write_bytes", "gpu_utilization_avg_percent",
    "peak_gpu_memory_bytes", "allocated_resources", "device_id", "measurement_method",
    "unavailable_reason",
}
ROUTINE_EVENTS = {
    "invocation", "inputs_versions_parameters", "progress", "stdout_stderr",
    "warnings_errors", "retries_checkpoints_cache", "artifacts_status",
}


def validate(document):
    errors = []
    if not isinstance(document, dict):
        return {"valid": False, "errors": ["顶层必须为映射"]}
    for key in ("schema_version", "dag_id", "scope", "tasks"):
        if key not in document:
            errors.append(f"缺少顶层字段：{key}")
    for key in ("schema_version", "dag_id"):
        if not isinstance(document.get(key), str) or not document.get(key):
            errors.append(f"{key}必须为非空字符串")
    if not isinstance(document.get("scope"), (str, dict)) or not document.get("scope"):
        errors.append("scope必须为非空字符串或映射")
    execution = document.get("execution", {})
    if not isinstance(execution, dict):
        errors.append("execution必须为映射")
    else:
        if "max_parallel" in execution:
            cap = execution["max_parallel"]
            if cap != "auto" and (type(cap) is not int or cap < 1):
                errors.append("max_parallel必须为auto或用户指定的正整数上限")
        policy = execution.get("resource_policy")
        if not isinstance(policy, dict):
            errors.append("缺少execution.resource_policy资源调度声明")
        else:
            if policy.get("allow_executor_adjustment") is not True:
                errors.append("resource_policy必须允许执行agent自行调整性能配额")
            if policy.get("allocator") != "execution_agent":
                errors.append("resource_policy.allocator必须为execution_agent")
            if policy.get("planning_device_info_required") is not False:
                errors.append("编写YAML不得要求设备信息：planning_device_info_required必须为false")
            if policy.get("device_probe_owner") != "execution_agent":
                errors.append("device_probe_owner必须为execution_agent")
            for field in ("device_probe", "budget_rule", "change_log"):
                if not isinstance(policy.get(field), str) or not policy[field].strip():
                    errors.append(f"resource_policy缺少{field}说明")
            adjustable = policy.get("adjustable_fields")
            if not isinstance(adjustable, list) or not all(isinstance(x, str) for x in adjustable):
                errors.append("resource_policy.adjustable_fields必须为字符串列表")
            elif not {"cpu_threads", "memory_gb", "gpu_count"}.issubset(adjustable):
                errors.append("可调字段必须包含CPU线程、内存及GPU数量")
        logging = execution.get("logging")
        if not isinstance(logging, dict):
            errors.append("缺少execution.logging运行/性能日志声明")
        else:
            if logging.get("enabled") is not True or logging.get("owner") != "execution_agent":
                errors.append("logging必须启用且由execution_agent负责")
            if logging.get("granularity") != "task_and_phase":
                errors.append("logging必须跟踪任务和阶段两级")
            for field in ("output_dir", "summary_file", "unavailable_metrics"):
                if not isinstance(logging.get(field), str) or not logging[field].strip():
                    errors.append(f"logging缺少{field}说明")
            for field, required in (("performance_metrics", PERFORMANCE_FIELDS), ("routine_events", ROUTINE_EVENTS)):
                values = logging.get(field)
                if not isinstance(values, list) or not all(isinstance(x, str) for x in values):
                    errors.append(f"logging.{field}必须为字符串列表")
                else:
                    missing = required - set(values)
                    if missing:
                        errors.append(f"logging.{field}缺少字段：{', '.join(sorted(missing))}")
    raw = document.get("tasks")
    if not isinstance(raw, list) or not raw:
        return {"valid": False, "errors": errors + ["tasks必须为非空列表"]}
    tasks = {}
    for index, task in enumerate(raw):
        if not isinstance(task, dict):
            errors.append(f"tasks[{index}]必须为映射")
            continue
        key = task.get("id")
        if not isinstance(key, str) or not re.fullmatch(r"[a-z][a-z0-9_-]*", key):
            errors.append(f"tasks[{index}]的id无效")
            continue
        if key in tasks:
            errors.append(f"重复task id：{key}")
        tasks[key] = task
        if "enabled" in task and type(task["enabled"]) is not bool:
            errors.append(f"{key}.enabled必须为布尔值")
        task_logging = task.get("logging")
        if not isinstance(task_logging, dict):
            errors.append(f"{key}缺少logging声明")
        else:
            if task_logging.get("phase_tracking") is not True:
                errors.append(f"{key}必须开启阶段日志phase_tracking")
            if not isinstance(task_logging.get("stdout_stderr"), str) or not task_logging["stdout_stderr"].strip():
                errors.append(f"{key}缺少stdout_stderr日志路径")
        resources = task.get("resources")
        if not isinstance(resources, dict):
            errors.append(f"{key}缺少resources性能配额")
        else:
            if resources.get("allocation_mode") not in ("adaptive", "fixed"):
                errors.append(f"{key}.resources缺少有效allocation_mode")
            for field in ("cpu_threads", "memory_gb", "gpu_count", "gpu_memory_gb"):
                if field == "gpu_memory_gb" and field not in resources:
                    continue
                value = resources.get(field)
                if value == "auto":
                    continue
                integer = field in ("cpu_threads", "gpu_count")
                valid_type = type(value) is int if integer else type(value) in (int, float)
                valid_range = False
                if valid_type and math.isfinite(value):
                    valid_range = value >= 0 if field.startswith("gpu_") else value > 0
                if not valid_type or not valid_range:
                    errors.append(f"{key}.resources.{field}必须为合法数值或auto")
        if not isinstance(task.get("needs"), list) or not all(isinstance(x, str) for x in task.get("needs", [])):
            errors.append(f"{key}.needs必须为字符串列表")
        elif len(set(task["needs"])) != len(task["needs"]):
            errors.append(f"{key}.needs存在重复")
        if not isinstance(task.get("outputs"), list) or not task["outputs"]:
            errors.append(f"{key}缺少非空outputs列表")
        if not task.get("acceptance"):
            errors.append(f"{key}缺少acceptance")
        if not any(task.get(x) for x in ("methods", "method", "steps", "analysis", "matching", "preprocessing")):
            errors.append(f"{key}缺少详细方法字段")
        refs = task.get("methods", [])
        if not isinstance(refs, list):
            errors.append(f"{key}.methods必须为引用列表")
        else:
            methods = document.get("methods", {})
            for ref in refs:
                if not isinstance(ref, str) or not isinstance(methods, dict) or ref not in methods:
                    errors.append(f"{key}引用未知method：{ref}")

    parents = {}
    for key, task in tasks.items():
        needs = task.get("needs", [])
        parents[key] = needs if isinstance(needs, list) and all(isinstance(x, str) for x in needs) else []
        for parent in parents[key]:
            if parent not in tasks:
                errors.append(f"{key}引用未知依赖：{parent}")
            elif tasks[parent].get("enabled", True) is False and task.get("enabled", True) is not False:
                errors.append(f"活动任务{key}依赖disabled任务{parent}")

    ancestors = {}
    active = set()
    order = []

    def visit(key):
        if key in ancestors:
            return ancestors[key]
        if key in active:
            raise ValueError(f"依赖成环，涉及：{key}")
        active.add(key)
        found = set()
        for parent in parents[key]:
            if parent in tasks:
                found.add(parent)
                found.update(visit(parent))
        active.remove(key)
        ancestors[key] = found
        order.append(key)
        return found

    try:
        for key in tasks:
            visit(key)
    except ValueError as exc:
        errors.append(str(exc))

    groups = document.get("parallel_groups", {})
    if not isinstance(groups, dict):
        errors.append("parallel_groups必须为映射")
    else:
        for name, group in groups.items():
            members = group.get("members") if isinstance(group, dict) else None
            if not isinstance(members, list) or not members or not all(isinstance(x, str) for x in members):
                errors.append(f"并行组{name}的members无效")
                continue
            if len(set(members)) != len(members):
                errors.append(f"并行组{name}含重复成员")
            for member in members:
                if member not in tasks:
                    errors.append(f"并行组{name}含未知任务：{member}")
            for a in members:
                for b in members:
                    if a in ancestors.get(b, set()):
                        errors.append(f"并行组{name}不是独立分支：{a}是{b}的前置")
    return {"valid": not errors, "task_count": len(tasks), "errors": errors,
            "topological_order": order if not errors else [],
            "limitation": "只校验结构声明；数据/方法真实性、资源可行性、日志实际采集及科学正确性需另行核查。"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dag", type=Path)
    args = parser.parse_args()
    try:
        document = yaml.load(args.dag.read_text(encoding="utf-8"), Loader=UniqueLoader)
        result = validate(document)
    except (OSError, ValueError, TypeError, yaml.YAMLError) as exc:
        result = {"valid": False, "errors": [str(exc)]}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["valid"] else 1


if __name__ == "__main__":
    sys.exit(main())
