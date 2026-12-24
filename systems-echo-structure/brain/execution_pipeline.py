"""Real Versioned Execution & Processing Pipeline (Zero-Demo Production Engine)."""

from __future__ import annotations

import time
from typing import Any, Callable

from . import PIPELINE_VERSION
from .storage import LocalStorage


class VersionedExecutionPipeline:
    """
    Executes every real user command, emotion/voice turn, agent run, and system process
    with semantic version stamping, millisecond step-by-step tracing, and SQLite WAL ledgering.
    """

    def __init__(self, storage: LocalStorage) -> None:
        self.storage = storage

    def _active_versions(self) -> tuple[str, str, int]:
        engine_ver = self.storage.get_setting("app_version", "") or "2.0.0"
        pipe_ver = self.storage.get_setting("pipeline_version", "") or PIPELINE_VERSION
        schema_raw = self.storage.get_setting("schema_version", "2")
        schema_ver = int(schema_raw) if schema_raw.isdigit() else 2
        return engine_ver, pipe_ver, schema_ver

    def execute_traced(
        self,
        process_type: str,
        input_summary: str,
        steps: list[tuple[str, Callable[[], Any]]],
    ) -> tuple[dict[str, Any], dict[str, Any]]:
        """
        Execute a list of (step_name, callable) stages sequentially, measuring each step's
        real elapsed milliseconds and committing the complete trace to execution_logs.
        Returns (step_outputs_dict, execution_receipt_dict).
        """
        engine_ver, pipe_ver, schema_ver = self._active_versions()
        t_start = time.perf_counter()
        outputs: dict[str, Any] = {}
        trace: list[dict[str, Any]] = []
        status = "completed"

        for step_name, fn in steps:
            s0 = time.perf_counter()
            try:
                res = fn()
                elapsed_ms = round((time.perf_counter() - s0) * 1000.0, 3)
                outputs[step_name] = res
                meta: dict[str, Any] = {}
                if isinstance(res, dict):
                    for key in ("primary_mood", "source", "matches", "provider", "chunk_count", "status", "ok"):
                        if key in res:
                            meta[key] = res[key]
                trace.append(
                    {
                        "step": step_name,
                        "status": "ok",
                        "duration_ms": elapsed_ms,
                        "meta": meta,
                    }
                )
            except Exception as exc:
                elapsed_ms = round((time.perf_counter() - s0) * 1000.0, 3)
                status = "error"
                trace.append(
                    {
                        "step": step_name,
                        "status": "error",
                        "duration_ms": elapsed_ms,
                        "meta": {"error": str(exc)},
                    }
                )
                total_ms = round((time.perf_counter() - t_start) * 1000.0, 3)
                receipt = self.storage.log_execution(
                    engine_version=engine_ver,
                    pipeline_version=pipe_ver,
                    schema_version=schema_ver,
                    process_type=process_type,
                    input_summary=input_summary,
                    status=status,
                    duration_ms=total_ms,
                    step_trace=trace,
                )
                raise

        total_ms = round((time.perf_counter() - t_start) * 1000.0, 3)
        receipt = self.storage.log_execution(
            engine_version=engine_ver,
            pipeline_version=pipe_ver,
            schema_version=schema_ver,
            process_type=process_type,
            input_summary=input_summary,
            status=status,
            duration_ms=total_ms,
            step_trace=trace,
        )
        return outputs, receipt

    def record_process(
        self,
        process_type: str,
        input_summary: str,
        status: str = "completed",
        duration_ms: float = 0.0,
        step_trace: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        engine_ver, pipe_ver, schema_ver = self._active_versions()
        return self.storage.log_execution(
            engine_version=engine_ver,
            pipeline_version=pipe_ver,
            schema_version=schema_ver,
            process_type=process_type,
            input_summary=input_summary,
            status=status,
            duration_ms=duration_ms,
            step_trace=step_trace or [],
        )

    def list_executions(self, limit: int = 30) -> list[dict[str, Any]]:
        return self.storage.list_executions(limit=limit)

    def get_stats(self) -> dict[str, Any]:
        return self.storage.execution_stats()
