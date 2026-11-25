"""Callbacks for the installed CAMEL task lifecycle, preserving its default logger."""

from camel.societies.workforce.workforce_callback import WorkforceCallback

from thesis_agents.observability.metrics import SOURCE_PHASES


class MetricsWorkforceCallback(WorkforceCallback):
    def __init__(self, observer):
        self.observer = observer

    def log_task_started(self, event):
        if event.task_id in SOURCE_PHASES:
            self.observer.begin_phase(event.task_id, "camel_task_post_to_result")

    def log_task_completed(self, event):
        if event.task_id in SOURCE_PHASES:
            self.observer.end_phase(event.task_id, "completed")

    def log_task_failed(self, event):
        if event.task_id in SOURCE_PHASES:
            self.observer.end_phase(event.task_id, "failed", "CAMELTaskFailure")

    def _ignore(self, event):
        pass

    log_message = log_task_created = log_task_decomposed = log_task_assigned = _ignore
    log_task_updated = log_worker_created = log_worker_deleted = log_all_tasks_completed = _ignore
