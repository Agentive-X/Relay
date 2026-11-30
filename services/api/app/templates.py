from .schemas import ScenarioOption, StepOption, WorkflowTemplate

WORKFLOW_TEMPLATES = (
    WorkflowTemplate(
        workflow_id="invoice_review",
        name="Invoice review",
        description="Validate a synthetic invoice and route review based on a configurable threshold.",
        trigger_description="A synthetic invoice is submitted for review.",
        required_steps=[
            StepOption(
                step_id="validate_invoice",
                label="Validate invoice fields",
                description="Check that a reference and non-negative amount are present.",
            ),
            StepOption(
                step_id="check_threshold",
                label="Check the configured review threshold",
                description="Compare the invoice amount with the draft threshold.",
            ),
            StepOption(
                step_id="approval_gate",
                label="Require human review before payment",
                description="The simulator never authorizes or makes a payment.",
            ),
        ],
        optional_step=StepOption(
            step_id="prepare_handoff",
            label="Prepare a finance handoff draft",
            description="A draft plan only; it is never sent or persisted.",
        ),
        scenarios=[
            ScenarioOption(
                scenario_id="happy_path",
                label="Invoice below threshold",
                description="A complete synthetic invoice for $1,250.",
            ),
            ScenarioOption(
                scenario_id="policy_exception",
                label="Invoice above threshold",
                description="A complete synthetic invoice for $7,500.",
            ),
            ScenarioOption(
                scenario_id="invalid_event",
                label="Missing invoice reference",
                description="An invalid synthetic invoice without a reference.",
            ),
        ],
    ),
    WorkflowTemplate(
        workflow_id="employee_onboarding",
        name="Employee onboarding",
        description="Validate a synthetic new-hire event and preview an onboarding checklist.",
        trigger_description="A synthetic new-hire record is added to the onboarding queue.",
        required_steps=[
            StepOption(
                step_id="validate_employee",
                label="Validate the new-hire event",
                description="Check that the employee reference and start date are present.",
            ),
            StepOption(
                step_id="check_manager",
                label="Check manager assignment",
                description="An unassigned manager requires human follow-up.",
            ),
            StepOption(
                step_id="access_approval_gate",
                label="Gate access changes on human approval",
                description="No account or permission is created by the simulator.",
            ),
        ],
        optional_step=StepOption(
            step_id="prepare_handoff",
            label="Prepare an onboarding handoff draft",
            description="A draft task plan only; it is never sent or persisted.",
        ),
        scenarios=[
            ScenarioOption(
                scenario_id="happy_path",
                label="Complete new-hire event",
                description="A synthetic employee with a start date and manager.",
            ),
            ScenarioOption(
                scenario_id="policy_exception",
                label="Manager not assigned",
                description="A synthetic employee event without a manager assignment.",
            ),
            ScenarioOption(
                scenario_id="invalid_event",
                label="Missing start date",
                description="An invalid synthetic employee event.",
            ),
        ],
    ),
    WorkflowTemplate(
        workflow_id="data_sync_preview",
        name="Data sync preview",
        description="Validate a synthetic change event and preview a bounded sync plan.",
        trigger_description="A synthetic source-change event is detected.",
        required_steps=[
            StepOption(
                step_id="validate_schema",
                label="Validate the source schema",
                description="Check the expected synthetic field set.",
            ),
            StepOption(
                step_id="check_row_limit",
                label="Check the preview row limit",
                description="Stop the preview when the synthetic event exceeds 250 rows.",
            ),
            StepOption(
                step_id="destination_approval_gate",
                label="Require approval before destination writes",
                description="No destination is connected and no records are written.",
            ),
        ],
        optional_step=StepOption(
            step_id="prepare_handoff",
            label="Prepare a sync review summary",
            description="A draft summary only; it is never sent or persisted.",
        ),
        scenarios=[
            ScenarioOption(
                scenario_id="happy_path",
                label="Valid change under row limit",
                description="A synthetic source change containing 120 rows.",
            ),
            ScenarioOption(
                scenario_id="policy_exception",
                label="Change exceeds row limit",
                description="A synthetic source change containing 600 rows.",
            ),
            ScenarioOption(
                scenario_id="invalid_event",
                label="Schema mismatch",
                description="A synthetic source change with an unexpected schema.",
            ),
        ],
    ),
)

TEMPLATE_BY_ID = {template.workflow_id: template for template in WORKFLOW_TEMPLATES}
