"""Compatible backend: request the sole tool already authorized by a phase policy."""

from thesis_agents.observability.metrics import model_usage, observed_call
from thesis_agents.orchestration.bounded_model import BoundedCompatibleModel


class PhaseToolCompatibleModel(BoundedCompatibleModel):
    def _run(self, messages, response_format=None, tools=None):
        with observed_call("llm_call", name=str(self.model_type)) as measurement:
            result = super()._run(messages, response_format, tools)
            measurement["usage"] = model_usage(result)
            return result

    async def _arun(self, messages, response_format=None, tools=None):
        with observed_call("llm_call", name=str(self.model_type)) as measurement:
            result = await super()._arun(messages, response_format, tools)
            measurement["usage"] = model_usage(result)
            return result

    def _prepare_request_config(self, tools=None):
        config = super()._prepare_request_config(tools)
        if tools and len(tools) == 1:
            # Phase policy selects the authorized tool; the model still supplies its arguments.
            config["tool_choice"] = {
                "type": "function",
                "function": {"name": tools[0]["function"]["name"]},
            }
        return config
