"""Adatta il riepilogo CAMEL ai contratti di pubblicazione del prototipo."""

from camel.societies.workforce.structured_output_handler import StructuredOutputHandler

from thesis_agents.orchestration.artifacts import ArtifactSession


class ArtifactTaskHandler(StructuredOutputHandler):
    """Il testo del worker non basta a dimostrare che abbia pubblicato il risultato."""

    def __init__(
        self, session: ArtifactSession, outputs: tuple[str, ...], inputs: tuple[str, ...] = ()
    ):
        self.session = session
        self.outputs = outputs
        self.inputs = inputs

    def _missing_outputs(self):
        missing = []
        for name in self.outputs:
            try:
                self.session.require(name, self.session.artifact_schema(name))
            except ValueError:
                missing.append(name)
        return missing

    def generate_structured_prompt(
        self, base_prompt, schema, examples=None, additional_instructions=None
    ):
        # Workers call this before astep: role inference cannot start without valid prerequisite
        # artifacts, including in auto mode.
        for name in self.inputs:
            self.session.require(name, self.session.artifact_schema(name))
        # CAMEL 0.2.90 prefixes tasks with examples of responses without tools. Preserve task,
        # parent, and dependencies while removing that formatting preamble. The marker belongs to
        # PROCESS_TASK_PROMPT in the pinned SDK.
        marker = "Here is the content of the task that you need to do:\n"
        _, found, task_context = base_prompt.partition(marker)
        if not found:
            raise RuntimeError("Unexpected CAMEL task prompt; check SDK compatibility")
        missing = self._missing_outputs()
        published = [name for name in self.outputs if name not in missing]
        return (
            "Execute the following task using your tools.\n"
            + marker
            + task_context
            + "\nCall get_context with arguments {} and read the returned input. "
            "Execute your role's tools to publish the following artifacts: "
            + ", ".join(self.outputs)
            + ".\nAlready published artifacts: "
            + (", ".join(published) or "none")
            + ".\nRemaining artifacts: "
            + (", ".join(missing) or "none")
            + ". Read get_context to reuse the validated results already available; "
            "do not regenerate or replace them. Complete the remaining tool calls. "
            "Publications require real tool calls; a single tool can publish multiple artifacts. "
            "Follow your role's empty-candidate instructions when there are no strategies. "
            "After successful publication, end with a JSON object containing "
            "content (a short summary) and failed (false). "
            "If a tool fails, correct the call or report failed=true."
        )

    def parse_structured_response(self, response_text, schema, fallback_values=None):
        result = super().parse_structured_response(response_text, schema, fallback_values)
        # Check before SingleAgentWorker reports DONE to CAMEL. This handler neither publishes
        # artifacts for the model nor repairs its data.
        missing = self._missing_outputs()
        if missing:
            return schema(
                content="Publication contract failed. Remaining artifacts: " + ", ".join(missing),
                failed=True,
            )
        return result
