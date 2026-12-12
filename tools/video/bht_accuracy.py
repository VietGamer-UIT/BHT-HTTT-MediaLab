"""Deterministic calculations for BHT educational explainers (no eval/exec)."""
from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Any


_REQUIRED = ("total_delay_ms", "bitrate_mbps", "distance_km", "propagation_speed_m_s")


def _positive_decimal(inputs: dict[str, Any], name: str) -> Decimal:
    value = inputs.get(name)
    if isinstance(value, bool) or not isinstance(value, (int, float, Decimal)):
        raise ValueError(f"Network delay input '{name}' phải là số.")
    try:
        number = Decimal(str(value))
    except (InvalidOperation, ValueError) as exc:
        raise ValueError(f"Network delay input '{name}' không hợp lệ.") from exc
    if not number.is_finite() or number <= 0:
        raise ValueError(f"Network delay input '{name}' phải hữu hạn và lớn hơn 0.")
    return number


def _number(value: Decimal) -> int | float:
    return int(value) if value == value.to_integral_value() else float(value)


def _text(value: Decimal) -> str:
    return format(value.normalize(), "f")


def calculate_network_delay(
    inputs: dict[str, Any],
    *,
    example_id: str,
    fact_refs: list[str] | None = None,
    source_refs: list[str] | None = None,
) -> dict[str, Any]:
    """Compute propagation/transmission delay and packet size from named inputs."""
    if not isinstance(inputs, dict):
        raise ValueError("Network delay inputs phải là object.")
    extra = sorted(set(inputs) - set(_REQUIRED))
    missing = sorted(set(_REQUIRED) - set(inputs))
    if extra:
        raise ValueError(f"Network delay có input không hỗ trợ: {', '.join(extra)}.")
    if missing:
        raise ValueError(f"Network delay thiếu input: {', '.join(missing)}.")

    total_ms = _positive_decimal(inputs, "total_delay_ms")
    rate_mbps = _positive_decimal(inputs, "bitrate_mbps")
    distance_km = _positive_decimal(inputs, "distance_km")
    speed_m_s = _positive_decimal(inputs, "propagation_speed_m_s")

    distance_m = distance_km * Decimal("1000")
    rate_bps = rate_mbps * Decimal("1000000")
    propagation_s = distance_m / speed_m_s
    propagation_ms = propagation_s * Decimal("1000")
    transmission_ms = total_ms - propagation_ms
    if transmission_ms <= 0:
        raise ValueError(
            "Tổng delay phải lớn hơn propagation delay; không thể suy ra transmission delay dương."
        )

    transmission_s = transmission_ms / Decimal("1000")
    packet_bits_decimal = rate_bps * transmission_s
    if packet_bits_decimal != packet_bits_decimal.to_integral_value():
        raise ValueError(
            "Kích thước gói tin không ra số nguyên bit (thường do độ trễ lan truyền là số thập phân vô hạn); "
            "không tự làm tròn. Kiểm tra lại khoảng cách, tốc độ lan truyền và tổng độ trễ."
        )
    packet_bits = int(packet_bits_decimal)
    packet_bytes = Decimal(packet_bits) / Decimal("8")
    packet_kb = packet_bytes / Decimal("1000")

    checks = {
        "delay_decomposition": propagation_ms + transmission_ms == total_ms,
        "bits_to_bytes": packet_bytes * Decimal("8") == Decimal(packet_bits),
        "decimal_kilobyte": packet_kb * Decimal("1000") == packet_bytes,
    }
    if not all(checks.values()):
        raise ArithmeticError("Kiểm tra ngược Network Delay thất bại.")

    serial_inputs = {
        "total_delay_ms": {"value": _number(total_ms), "unit": "ms"},
        "bitrate_mbps": {"value": _number(rate_mbps), "unit": "Mbps"},
        "distance_km": {"value": _number(distance_km), "unit": "km"},
        "propagation_speed_m_s": {"value": _number(speed_m_s), "unit": "m/s"},
    }
    return {
        "id": example_id,
        "type": "network_delay",
        "provenance_type": "derived_calculation",
        "inputs": serial_inputs,
        "formula": "L = R_bps x (d_total_ms / 1000 - (d_km x 1000) / s_m_s)",
        "steps": [
            {
                "id": "propagation-delay",
                "formula": "d_prop = d / s",
                "substitution": f"{_text(distance_m)} m / {_text(speed_m_s)} m/s",
                "value": _number(propagation_s),
                "unit": "s",
                "explanation_vi": "Thời gian tín hiệu lan truyền giữa hai router.",
            },
            {
                "id": "transmission-delay",
                "formula": "d_trans = d_total - d_prop",
                "substitution": f"{_text(total_ms)} ms - {_text(propagation_ms)} ms",
                "value": _number(transmission_ms),
                "unit": "ms",
                "explanation_vi": "Thời gian đưa toàn bộ bit của packet lên đường truyền.",
            },
            {
                "id": "packet-length",
                "formula": "L = R x d_trans",
                "substitution": f"{_text(rate_bps)} bit/s x {_text(transmission_s)} s",
                "value": packet_bits,
                "unit": "bit",
                "explanation_vi": "Số bit được truyền trong khoảng transmission delay.",
            },
            {
                "id": "byte-conversion",
                "formula": "bytes = bits / 8; kB = bytes / 1,000",
                "substitution": (
                    f"{packet_bits} / 8 = {_text(packet_bytes)} bytes; "
                    f"{_text(packet_bytes)} / 1,000 = {_text(packet_kb)} kB"
                ),
                "value": _number(packet_kb),
                "unit": "kB",
                "explanation_vi": "Dùng 8 bit = 1 byte và kB thập phân.",
            },
        ],
        "results": {
            "total_delay_ms": _number(total_ms),
            "propagation_delay_ms": _number(propagation_ms),
            "transmission_delay_ms": _number(transmission_ms),
            "packet_length_bits": packet_bits,
            "packet_length_bytes": _number(packet_bytes),
            "packet_length_kB": _number(packet_kb),
            "bits_per_byte": 8,
            "decimal_bytes_per_kB": 1000,
        },
        "checks": checks,
        "fact_refs": sorted(set(fact_refs or [])),
        "source_refs": sorted(set(source_refs or [])),
        "assumptions": [
            "Bỏ qua processing delay và queuing delay theo đề bài.",
            "1 byte = 8 bit.",
            "1 kB = 1,000 bytes (hệ thập phân).",
            "Không làm tròn packet bit count.",
        ],
        "rounding": "Không làm tròn trung gian; phép tính dùng Decimal.",
    }
