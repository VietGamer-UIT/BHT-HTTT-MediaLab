"""Deterministic worked-example engines for BHT operating-systems lessons."""
from __future__ import annotations
from typing import Any

def _int(value: Any, name: str, minimum: int = 0) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{name} phải là số nguyên >= {minimum}.")
    return value

def _paging_inputs(inputs: dict[str, Any]):
    if set(inputs) - {"reference_string", "frame_count", "algorithms"}:
        raise ValueError("Paging inputs chứa trường không được hỗ trợ.")
    refs = inputs.get("reference_string")
    if not isinstance(refs, list) or not refs or len(refs) > 500:
        raise ValueError("reference_string phải là mảng 1..500 trang.")
    for page in refs:
        if isinstance(page, bool) or not isinstance(page, (int, str)):
            raise ValueError("Mỗi page reference phải là string hoặc integer.")
        if isinstance(page, str) and (not page.strip() or len(page) > 32):
            raise ValueError("Page reference dạng chuỗi phải có 1..32 ký tự.")
    frames = _int(inputs.get("frame_count"), "frame_count", 1)
    if frames > 32:
        raise ValueError("frame_count tối đa là 32.")
    algorithms = inputs.get("algorithms", ["FIFO", "OPT", "LRU"])
    if not isinstance(algorithms, list) or not algorithms:
        raise ValueError("algorithms phải là danh sách không rỗng.")
    normalized = [str(item).upper() for item in algorithms]
    if len(set(normalized)) != len(normalized) or any(x not in {"FIFO", "OPT", "LRU"} for x in normalized):
        raise ValueError("Chỉ hỗ trợ mỗi thuật toán FIFO, OPT, LRU tối đa một lần.")
    return refs, frames, normalized

def _run_paging_algorithm(refs: list[int | str], frame_count: int, algorithm: str) -> dict[str, Any]:
    frames: list[int | str | None] = [None] * frame_count
    fifo_order: list[int | str] = []
    last_used: dict[int | str, int] = {}
    steps: list[dict[str, Any]] = []
    faults = hits = 0
    for index, page in enumerate(refs):
        hit = page in frames
        evicted = None
        if hit:
            hits += 1
        else:
            faults += 1
            free_slot = next((slot for slot, resident in enumerate(frames) if resident is None), None)
            if free_slot is not None:
                frames[free_slot] = page
            else:
                if algorithm == "FIFO":
                    victim = fifo_order.pop(0)
                elif algorithm == "LRU":
                    victim = min((p for p in frames if p is not None), key=lambda p: last_used[p])
                else:
                    future = refs[index + 1:]
                    def next_use(candidate: int | str) -> int:
                        try:
                            return future.index(candidate)
                        except ValueError:
                            return len(future) + 1
                    victim = max((p for p in frames if p is not None), key=next_use)
                evicted = victim
                frames[frames.index(victim)] = page
                if algorithm == "FIFO":
                    fifo_order.append(page)
            if algorithm == "FIFO" and page not in fifo_order:
                fifo_order.append(page)
        last_used[page] = index
        steps.append({"step": index + 1, "page": page, "frames": list(frames), "hit": hit,
                      "fault": not hit, "evicted": evicted, "hits_so_far": hits, "faults_so_far": faults})
    return {"algorithm": algorithm, "steps": steps, "page_faults": faults, "hits": hits,
            "hit_rate": round(hits / len(refs), 6), "fault_rate": round(faults / len(refs), 6)}

def calculate_paging(inputs: dict[str, Any], *, example_id: str = "paging") -> dict[str, Any]:
    refs, frame_count, algorithms = _paging_inputs(inputs)
    results = {name: _run_paging_algorithm(refs, frame_count, name) for name in algorithms}
    ranking = sorted(({"algorithm": name, "page_faults": item["page_faults"], "hits": item["hits"]}
                      for name, item in results.items()), key=lambda item: (item["page_faults"], item["algorithm"]))
    return {"id": example_id, "type": "paging", "provenance_type": "derived_calculation",
            "inputs": {"reference_string": list(refs), "frame_count": frame_count, "algorithms": algorithms},
            "results": {"algorithms": results, "comparison": ranking,
                        "best_page_fault_count": ranking[0]["page_faults"], "reference_count": len(refs)},
            "assumptions": ["Mỗi page reference là một lần truy cập trang.",
                            "Frame ban đầu rỗng; không tính chi phí I/O hoặc thời gian thực thi.",
                            "OPT dùng toàn bộ chuỗi tham chiếu đã biết trước."],
            "reverse_checks": {name: item["hits"] + item["page_faults"] == len(refs)
                               for name, item in results.items()}}

def _matrix(value: Any, name: str, processes: int, resources: int) -> list[list[int]]:
    if not isinstance(value, list) or len(value) != processes:
        raise ValueError(f"{name} phải có {processes} hàng.")
    result = []
    for row in value:
        if not isinstance(row, list) or len(row) != resources:
            raise ValueError(f"Mỗi hàng của {name} phải có {resources} tài nguyên.")
        result.append([_int(cell, name) for cell in row])
    return result

def _banker_safety(available: list[int], allocation: list[list[int]], need: list[list[int]]) -> dict[str, Any]:
    work = list(available)
    finish = [False] * len(allocation)
    sequence: list[int] = []
    steps = []
    while True:
        selected = next((p for p, row in enumerate(need)
                         if not finish[p] and all(required <= free for required, free in zip(row, work))), None)
        if selected is None:
            break
        before = list(work)
        work = [free + held for free, held in zip(work, allocation[selected])]
        finish[selected] = True
        sequence.append(selected)
        steps.append({"process": f"P{selected}", "need": list(need[selected]), "work_before": before,
                      "allocation_released": list(allocation[selected]), "work_after": list(work)})
    safe = all(finish)
    return {"safe": safe, "safe_sequence": [f"P{i}" for i in sequence] if safe else [],
            "unfinished_processes": [f"P{i}" for i, done in enumerate(finish) if not done],
            "steps": steps, "work_final": work}

def calculate_bankers(inputs: dict[str, Any], *, example_id: str = "bankers") -> dict[str, Any]:
    allowed = {"available", "allocation", "maximum", "request", "process_index"}
    if set(inputs) - allowed:
        raise ValueError("Banker's inputs chứa trường không được hỗ trợ.")
    allocation_raw, maximum_raw, available_raw = inputs.get("allocation"), inputs.get("maximum"), inputs.get("available")
    if not isinstance(allocation_raw, list) or not allocation_raw or len(allocation_raw) > 32:
        raise ValueError("allocation phải là ma trận 1..32 process.")
    if not isinstance(available_raw, list) or not 1 <= len(available_raw) <= 16:
        raise ValueError("available phải có 1..16 loại tài nguyên.")
    process_count, resources = len(allocation_raw), len(available_raw)
    available = [_int(value, "available") for value in available_raw]
    allocation = _matrix(allocation_raw, "allocation", process_count, resources)
    maximum = _matrix(maximum_raw, "maximum", process_count, resources)
    total_resources = [
        available[r] + sum(allocation[p][r] for p in range(process_count))
        for r in range(resources)
    ]
    for p in range(process_count):
        if any(a > m for a, m in zip(allocation[p], maximum[p])):
            raise ValueError(f"Allocation của P{p} vượt Maximum.")
        if any(m > total for m, total in zip(maximum[p], total_resources)):
            raise ValueError(f"Maximum claim của P{p} vượt tổng tài nguyên hệ thống.")
    need = [[m - a for m, a in zip(maximum[p], allocation[p])] for p in range(process_count)]
    safety = _banker_safety(available, allocation, need)
    request_result = None
    if "request" in inputs or "process_index" in inputs:
        if "request" not in inputs or "process_index" not in inputs:
            raise ValueError("request và process_index phải được cung cấp cùng nhau.")
        process = _int(inputs["process_index"], "process_index")
        if process >= process_count:
            raise ValueError("process_index nằm ngoài ma trận.")
        request_raw = inputs["request"]
        if not isinstance(request_raw, list) or len(request_raw) != resources:
            raise ValueError("request phải có đúng số loại tài nguyên.")
        request = [_int(value, "request") for value in request_raw]
        if any(req > required for req, required in zip(request, need[process])):
            status, trial_safety = "denied_exceeds_need", None
        elif any(req > free for req, free in zip(request, available)):
            status, trial_safety = "wait_insufficient_available", None
        else:
            trial_available = [free - req for free, req in zip(available, request)]
            trial_allocation = [list(row) for row in allocation]
            trial_allocation[process] = [held + req for held, req in zip(allocation[process], request)]
            trial_need = [list(row) for row in need]
            trial_need[process] = [required - req for required, req in zip(need[process], request)]
            trial_safety = _banker_safety(trial_available, trial_allocation, trial_need)
            status = "granted_safe" if trial_safety["safe"] else "denied_unsafe_state"
        request_result = {"process": f"P{process}", "request": request, "status": status,
                          "trial_safety": trial_safety}
    return {"id": example_id, "type": "bankers", "provenance_type": "derived_calculation",
            "inputs": {"available": available, "allocation": allocation, "maximum": maximum,
                       "request": inputs.get("request"), "process_index": inputs.get("process_index")},
            "results": {"need_matrix": need, "safety": safety, "safe": safety["safe"],
                        "safe_sequence": safety["safe_sequence"], "request_result": request_result},
            "assumptions": ["Banker's safety check dùng Available, Allocation và Maximum đã cho.",
                            "Một request chỉ được cấp khi không vượt Need/Available và trạng thái sau cấp vẫn an toàn.",
                            "Đây là mô phỏng trạng thái, không mô phỏng thời gian hoặc I/O."],
            "reverse_checks": {"need_equals_maximum_minus_allocation": all(
                need[p][r] == maximum[p][r] - allocation[p][r]
                for p in range(process_count) for r in range(resources)),
                "safe_sequence_covers_all_processes": not safety["safe"] or len(safety["safe_sequence"]) == process_count}}

def calculate_working_set(inputs: dict[str, Any], *, example_id: str = "working_set") -> dict[str, Any]:
    """Working set over the last delta references, plus the D > m thrashing test."""
    if set(inputs) - {"reference_string", "delta", "process_wss", "total_frames"}:
        raise ValueError("Working set inputs chứa trường không được hỗ trợ.")
    refs, _, _ = _paging_inputs({"reference_string": inputs.get("reference_string"), "frame_count": 1})
    delta = _int(inputs.get("delta"), "delta", 1)
    window = refs[-delta:]
    seen: list[int | str] = []
    for page in window:
        if page not in seen:
            seen.append(page)
    working_set = sorted(seen, key=lambda p: (isinstance(p, str), p))
    results: dict[str, Any] = {
        "window": window,
        "window_is_whole_string": delta >= len(refs),
        "working_set": working_set,
        "wss": len(working_set),
        "duplicates_removed": len(window) - len(working_set),
    }
    demand = inputs.get("process_wss")
    if demand is not None:
        if not isinstance(demand, dict) or not demand:
            raise ValueError("process_wss phải là object tên tiến trình -> WSS.")
        wss = {str(name): _int(value, f"WSS của {name}") for name, value in demand.items()}
        total = sum(wss.values())
        results["process_wss"] = wss
        results["total_demand"] = total
        if inputs.get("total_frames") is not None:
            frames = _int(inputs.get("total_frames"), "total_frames", 1)
            results["total_frames"] = frames
            results["thrashing_risk"] = total > frames
            results["frames_short"] = max(0, total - frames)
    elif inputs.get("total_frames") is not None:
        raise ValueError("total_frames cần đi kèm process_wss.")
    return {"id": example_id, "type": "working_set", "provenance_type": "derived_calculation",
            "inputs": {k: v for k, v in inputs.items()}, "results": results,
            "notes": ["Working set đếm số trang khác nhau trong delta lần tham chiếu gần nhất.",
                      "D = tổng WSS; D > m nghĩa là có nguy cơ thrashing theo mô hình working set."],
            "reverse_checks": {
                "window_length_is_min_delta_len": len(window) == min(delta, len(refs)),
                "every_page_in_window_is_in_set": all(p in working_set for p in window),
                "demand_is_sum": demand is None or results["total_demand"] == sum(results["process_wss"].values())}}

def calculate_worked_example(example: dict[str, Any]) -> dict[str, Any]:
    kind, example_id = example.get("type"), str(example.get("id") or "example")
    if kind == "network_delay":
        from tools.video.bht_accuracy import calculate_network_delay
        return calculate_network_delay(example["inputs"], example_id=example_id,
            fact_refs=example.get("fact_refs", []), source_refs=example.get("source_refs", []))
    if kind == "paging":
        result = calculate_paging(example["inputs"], example_id=example_id)
    elif kind == "bankers":
        result = calculate_bankers(example["inputs"], example_id=example_id)
    elif kind == "working_set":
        result = calculate_working_set(example["inputs"], example_id=example_id)
    else:
        raise ValueError(f"Không hỗ trợ worked example type: {kind!r}.")
    result["fact_refs"] = list(example.get("fact_refs", []))
    result["source_refs"] = list(example.get("source_refs", []))
    return result
