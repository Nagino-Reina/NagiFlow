"""Named, typed MCP tools forwarding to the same local core as the CLI and UI."""

from pathlib import Path
import inspect
from typing import Annotated
from uuid import uuid4

from pydantic import BeforeValidator

from mcp.server.mcpserver import MCPServer

from .composition import Composition
from .contracts.media import ModuleBinding
from .contracts import narration as narration_contracts
from .transport import call
from .storage import canonical


def make_server(workspace: Path) -> MCPServer:
    server = MCPServer("NagiFlow D1")

    def command(
        operation,
        *,
        workspace_id=None,
        project_id=None,
        expected_revision=None,
        idempotency_key=None,
        arguments=None,
    ):
        return call(
            workspace,
            {
                "protocol_version": 1,
                "request_id": uuid4().hex,
                "operation": operation,
                "workspace_id": workspace_id,
                "project_id": project_id,
                "expected_revision": expected_revision,
                "idempotency_key": idempotency_key,
                "arguments": arguments or {},
            },
        )

    @server.tool()
    def workspace_describe() -> dict:
        """Discover this local proof workspace and supported operations."""
        return command("workspace.describe")

    @server.tool()
    def operations_describe() -> dict:
        """Read versioned argument schemas and mutation annotations."""
        return command("operations.describe")

    @server.tool()
    def module_list(workspace_id: str) -> dict:
        """List curated modules, exact bindings, readiness and verification limits."""
        return command("module.list", workspace_id=workspace_id)

    @server.tool()
    def module_inspect(workspace_id: str, binding: ModuleBinding) -> dict:
        """Inspect one exact binding without installing or executing provider code."""
        return command(
            "module.inspect",
            workspace_id=workspace_id,
            arguments={"binding": binding.model_dump()},
        )

    @server.tool()
    def module_probe(workspace_id: str, binding: ModuleBinding) -> dict:
        """Explicitly probe a curated installed implementation, without quality certification."""
        return command(
            "module.probe",
            workspace_id=workspace_id,
            arguments={"binding": binding.model_dump()},
        )

    @server.tool()
    def module_enable(workspace_id: str, binding: ModuleBinding) -> dict:
        """Select a compatible probed binding for new work; retain existing bindings."""
        return command(
            "module.enable",
            workspace_id=workspace_id,
            arguments={"binding": binding.model_dump()},
        )

    @server.tool()
    def module_disable(workspace_id: str, binding: ModuleBinding) -> dict:
        """Stop new admissions; accepted work drains on its pinned implementation."""
        return command(
            "module.disable",
            workspace_id=workspace_id,
            arguments={"binding": binding.model_dump()},
        )

    @server.tool()
    def project_create(workspace_id: str, name: str, idempotency_key: str) -> dict:
        """Create a project. Retrying the same intent returns its durable receipt."""
        return command(
            "project.create",
            workspace_id=workspace_id,
            idempotency_key=idempotency_key,
            arguments={"name": name},
        )

    @server.tool()
    def project_summary(workspace_id: str, project_id: str) -> dict:
        """Inspect one explicit project and its revision without desktop selection."""
        return command(
            "project.summary", workspace_id=workspace_id, project_id=project_id
        )

    @server.tool()
    def asset_import(
        workspace_id: str,
        project_id: str,
        expected_revision: int,
        idempotency_key: str,
        path: str,
        kind: str,
    ) -> dict:
        """Copy one fixed proof asset from a granted import root (up to 64 MiB)."""
        return command(
            "asset.import",
            workspace_id=workspace_id,
            project_id=project_id,
            expected_revision=expected_revision,
            idempotency_key=idempotency_key,
            arguments={"path": path, "kind": kind},
        )

    @server.tool()
    def composition_set(
        workspace_id: str,
        project_id: str,
        expected_revision: int,
        idempotency_key: str,
        composition: Composition,
    ) -> dict:
        """Replace the proof composition with explicit version-pinned asset layers."""
        return command(
            "composition.set",
            workspace_id=workspace_id,
            project_id=project_id,
            expected_revision=expected_revision,
            idempotency_key=idempotency_key,
            arguments={"composition": composition.model_dump()},
        )

    @server.tool()
    def export_submit(
        workspace_id: str, project_id: str, expected_revision: int, idempotency_key: str
    ) -> dict:
        """Queue an immutable composition snapshot; disconnect does not erase the job."""
        return command(
            "export.submit",
            workspace_id=workspace_id,
            project_id=project_id,
            expected_revision=expected_revision,
            idempotency_key=idempotency_key,
        )

    @server.tool()
    def preview_render_range(
        workspace_id: str,
        project_id: str,
        expected_revision: int,
        idempotency_key: str,
        start: int,
        end: int,
    ) -> dict:
        """Queue one frame [start, end) for the proof's native media presentation."""
        return command(
            "preview.render_range",
            workspace_id=workspace_id,
            project_id=project_id,
            expected_revision=expected_revision,
            idempotency_key=idempotency_key,
            arguments={"start": start, "end": end},
        )

    @server.tool()
    def preview_open(
        workspace_id: str,
        project_id: str,
        expected_revision: int,
        idempotency_key: str,
        quality: str = "full",
    ) -> dict:
        """Pin a transient preview session. Core restart expires its native state."""
        return command(
            "preview.open",
            workspace_id=workspace_id,
            project_id=project_id,
            expected_revision=expected_revision,
            idempotency_key=idempotency_key,
            arguments={"quality": quality},
        )

    @server.tool()
    def preview_frame(
        workspace_id: str, project_id: str, session_id: str, frame: int
    ) -> dict:
        """Read one bounded native RGBA/PCM slot; release its token after copying."""
        return command(
            "preview.frame",
            workspace_id=workspace_id,
            project_id=project_id,
            arguments={"session_id": session_id, "frame": frame},
        )

    @server.tool()
    def preview_release(
        workspace_id: str, project_id: str, session_id: str, token: str
    ) -> dict:
        """Release a copied frame slot; repeated release is harmless."""
        return command(
            "preview.release",
            workspace_id=workspace_id,
            project_id=project_id,
            arguments={"session_id": session_id, "token": token},
        )

    @server.tool()
    def preview_heartbeat(workspace_id: str, project_id: str, session_id: str) -> dict:
        """Keep an open preview alive while its owner inspects or edits controls."""
        return command(
            "preview.heartbeat",
            workspace_id=workspace_id,
            project_id=project_id,
            arguments={"session_id": session_id},
        )

    @server.tool()
    def preview_close(workspace_id: str, project_id: str, session_id: str) -> dict:
        """Close transient native state without cancelling durable exports."""
        return command(
            "preview.close",
            workspace_id=workspace_id,
            project_id=project_id,
            arguments={"session_id": session_id},
        )

    @server.tool()
    def job_inspect(workspace_id: str, project_id: str, job_id: str) -> dict:
        """Read durable job status within its originating project."""
        return command(
            "job.inspect",
            workspace_id=workspace_id,
            project_id=project_id,
            arguments={"job_id": job_id},
        )

    descriptions = command("operations.describe")["result"]["operations"]
    for operation, inputs, _, effect, _, _ in narration_contracts.OPERATIONS:
        if operation not in descriptions:
            continue

        def install_tool(operation, inputs, effect):
            wire_inputs = Annotated[
                inputs,
                BeforeValidator(
                    lambda value: inputs.model_validate_json(canonical(value))
                ),
            ]

            def handler(**kwargs):
                arguments = kwargs.pop("arguments").model_dump(mode="json")
                return command(operation, arguments=arguments, **kwargs)

            annotations = {
                "workspace_id": str,
                "project_id": str,
                "arguments": wire_inputs,
                "return": dict,
            }
            if effect != "query":
                annotations.update(expected_revision=int, idempotency_key=str)
            handler.__name__ = operation.replace(".", "_")
            handler.__doc__ = f"Execute {operation} through the scoped single writer; preserve contract v1."
            handler.__annotations__ = annotations
            handler.__signature__ = inspect.Signature(
                [
                    inspect.Parameter(
                        name, inspect.Parameter.KEYWORD_ONLY, annotation=model
                    )
                    for name, model in annotations.items()
                    if name != "return"
                ],
                return_annotation=dict,
            )
            server.tool()(handler)

        install_tool(operation, inputs, effect)

    if "job.wait" in descriptions:

        @server.tool()
        def job_wait(
            workspace_id: str, project_id: str, job_id: str, after_sequence: int = 0
        ) -> dict:
            """Read a bounded immediate job/event snapshot after a durable sequence cursor."""
            return command(
                "job.wait",
                workspace_id=workspace_id,
                project_id=project_id,
                arguments={"job_id": job_id, "after_sequence": after_sequence},
            )

    return server
