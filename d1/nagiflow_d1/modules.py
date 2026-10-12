"""Curated in-memory module registry; provider imports belong to bootstrap."""

from dataclasses import dataclass
import threading

from .contracts.errors import CommandError
from .contracts.media import MediaOperation, ModuleBinding, ModuleManifest, ProbeReport
from .contracts.ports import MediaBackend


@dataclass
class RegisteredModule:
    module: MediaBackend
    manifest: ModuleManifest
    probe: ProbeReport | None = None
    enabled: bool = False


class ModuleRegistry:
    def __init__(self):
        self.records: dict[ModuleBinding, RegisteredModule] = {}
        self.selected: ModuleBinding | None = None
        self.lock = threading.RLock()

    def register(self, module: MediaBackend) -> ModuleBinding:
        manifest = ModuleManifest.model_validate(module.manifest)
        with self.lock:
            if manifest.binding in self.records:
                raise CommandError("duplicate_module", "Binding already registered")
            self.records[manifest.binding] = RegisteredModule(module, manifest)
        return manifest.binding

    def record(self, binding: ModuleBinding) -> RegisteredModule:
        record = self.records.get(binding)
        if record is None:
            raise CommandError(
                "missing_module", "Exact pinned module binding is not registered"
            )
        return record

    def probe(self, binding: ModuleBinding) -> dict:
        with self.lock:
            record = self.record(binding)
            if binding.contract_major != 1:
                raise CommandError(
                    "incompatible_module", "Host supports media contract major 1"
                )
            try:
                report = ProbeReport.model_validate(record.module.probe())
                if not set(report.operations).issubset(record.manifest.operations):
                    raise ValueError("Probe added undeclared operations")
                record.probe = report
            except Exception as exc:
                record.probe = ProbeReport(ready=False, reason=str(exc)[:1000])
            return self.describe(binding)

    def enable(self, binding: ModuleBinding) -> dict:
        with self.lock:
            record = self.record(binding)
            if binding.contract_major != 1:
                raise CommandError(
                    "incompatible_module", "Host supports media contract major 1"
                )
            if record.probe is None or not record.probe.ready:
                raise CommandError(
                    "module_unavailable", "A successful explicit probe is required"
                )
            if self.selected is not None:
                self.record(self.selected).enabled = False
            self.selected = binding
            record.enabled = True
            return self.describe(binding)

    def disable(self, binding: ModuleBinding) -> dict:
        with self.lock:
            self.record(binding).enabled = False
            return {**self.describe(binding), "policy": "drain_accepted_work"}

    def admit(self, operation: MediaOperation) -> ModuleBinding:
        with self.lock:
            if self.selected is None:
                raise CommandError("unsupported_capability", "No media module selected")
            record = self.record(self.selected)
            if not record.enabled:
                raise CommandError(
                    "module_disabled", "Module is draining; new admission is disabled"
                )
            self.resolve_pinned(self.selected, operation)
            return self.selected

    def resolve_pinned(
        self, binding: ModuleBinding, operation: MediaOperation
    ) -> MediaBackend:
        with self.lock:
            record = self.record(binding)
            if binding.contract_major != 1:
                raise CommandError(
                    "incompatible_module", "Unsupported pinned interface version"
                )
            if record.probe is None or not record.probe.ready:
                raise CommandError(
                    "module_unavailable", "Pinned installation is unavailable"
                )
            if operation not in record.probe.operations:
                raise CommandError(
                    "unsupported_capability",
                    "Operation was not probed for this binding",
                )
            # Accepted work drains on retained bindings even after disabling/switching.
            return record.module

    def available(self, operation: MediaOperation) -> bool:
        try:
            self.admit(operation)
            return True
        except CommandError:
            return False

    def describe(self, binding: ModuleBinding) -> dict:
        with self.lock:
            record = self.record(binding)
            compatible = binding.contract_major == 1
            return {
                "manifest": record.manifest.model_dump(mode="json"),
                "compatible": compatible,
                "enabled": record.enabled,
                "selected": self.selected == binding,
                "declared": list(record.manifest.operations),
                "probed": list(record.probe.operations) if record.probe else [],
                "ready": compatible and record.probe is not None and record.probe.ready,
                "reason": "Unsupported media contract major"
                if not compatible
                else record.probe.reason
                if record.probe
                else "Not probed",
                "verified": [],
            }

    def list(self) -> list[dict]:
        with self.lock:
            return [self.describe(binding) for binding in self.records]
