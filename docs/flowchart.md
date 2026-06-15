# Smoothie AI Generator Flow Chart

This diagram reflects the current source tree and runtime path in the project.

```mermaid
flowchart TD
    %% --------------------------
    %% App startup and scheduler
    %% --------------------------
    A[main.py] --> B[setup_logging_filters()]
    B --> C[load settings from .env]
    C --> D[create_app()]
    D --> E[SchedulerManager]
    E --> F[BackgroundScheduler]
    E --> G[WorkflowExecutor]
    D --> H[register api_blueprint]
    D --> I[Flask app.run()]

    %% --------------------------
    %% Scheduler API
    %% --------------------------
    H --> J[/api/schedule/health]
    H --> K[/api/schedule/status]
    H --> L[/api/schedule/trigger]
    L --> M[background thread]
    M --> N[SchedulerManager.trigger_now()]

    %% --------------------------
    %% Workflow execution
    %% --------------------------
    F --> O[CronTrigger<br/>day_of_week + time + timezone]
    O --> P[WorkflowExecutor.run()]
    N --> P
    P --> Q[WorkflowExecutor.execute()]
    Q --> R[build_graph()]
    R --> S[compiled LangGraph]
    S --> T[graph.ainvoke(initial state)]

    %% --------------------------
    %% LangGraph pipeline
    %% --------------------------
    T --> U[START]
    U --> V[coordinator<br/>recipe_coordinator_node]
    V --> W[route_coordinator_node]
    W --> X[Send one daily_recipe_worker per day]

    subgraph Generation[Parallel recipe generation]
        X --> Y[daily_recipe_worker]
        Y --> Y1[RecipeAgent]
        Y1 --> Y2[PromptLoader<br/>app/prompts/smoothie_plan.md]
        Y2 --> Y3[llm_service.llm<br/>ChatOpenAI]
        Y3 --> Y4[Structured SmoothiePlan output]
        Y4 --> Y5[Local dietary checks + retries]
        Y5 --> Z[raw_recipes += 1<br/>completed_workers += 1]
    end

    Z --> AA[global_validation_node]
    AA --> AB{enough workers yet?}
    AB -- no --> AC[END / wait]
    AB -- yes --> AD{plan valid?}

    AD -- yes --> AE[coach_email_node]
    AD -- no --> AF{repair_attempts < max_retries?}
    AF -- yes --> AG[smoothie_repair_node]
    AF -- no --> AH[END]

    AG --> AG1[RecipeRepairAgent]
    AG1 --> AG2[PromptLoader<br/>app/prompts/smoothie_repair.md]
    AG2 --> AG3[llm_service.llm<br/>ChatOpenAI]
    AG3 --> AG4[Targeted recipe repair]
    AG4 --> V

    AE --> AE1[CoachEmailAgent]
    AE1 --> AE2[PromptLoader<br/>app/prompts/coach_email.md]
    AE2 --> AE3[Structured CoachEmailContent]
    AE3 --> AE4[strip_markdown_text()]
    AE4 --> AI[html_render_node]
    AI --> AI1[TemplateService]
    AI1 --> AI2[Jinja template<br/>app/templates/smoothie_email.html]
    AI2 --> AJ[html_content]
    AJ --> AK[email_sender_node]
    AK --> AK1[EmailService]
    AK1 --> AK2[Resend API]
    AK2 --> AL[END]

    %% --------------------------
    %% Shared configuration/state
    %% --------------------------
    C --> S1[settings<br/>smoothie + email + schedule]
    S1 --> Y1
    S1 --> AG1
    S1 --> AE1
    S1 --> AK1
    S1 --> AA
    S1 --> E

    subgraph Data[Core data models]
        D1[SmoothieWorkflowState]
        D2[SmoothiePlan]
        D3[SmoothieRecipe]
        D4[CoachEmailContent]
    end

    T -. carries .-> D1
    Y4 -. produces .-> D2
    Y4 -. produces .-> D3
    AE3 -. produces .-> D4
```

## Notes

- The current codebase has source files for `recipe_node`, `global_validation_node`, `smoothie_repair_node`, `coach_email_node`, `html_render_node`, and `email_sender_node`.
- `tests/test_duplicate_validation_node.py` still references a `duplicate_validation_node.py` source file that is not present in `app/nodes/`, so that test module looks stale relative to the current implementation.
- The older docs mentioned a `nut_validation_node`; that logic now appears to be folded into the recipe worker and global validation/repair flow.
