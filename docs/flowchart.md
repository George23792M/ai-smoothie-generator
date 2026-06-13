# Smoothie AI Generator Flow Chart

This document shows the actual end-to-end application flow, from startup to email delivery.

For a simpler version for non-technical users, see [flowchart_non_technical.md](d:/llm-projects/smoothie-ai-generator/docs/flowchart_non_technical.md).

```mermaid
flowchart TD
    A[main.py] --> B[build_graph()]
    B --> C[Compiled LangGraph]
    C --> D[graph.ainvoke(initial state)]
    D --> E[START]
    E --> F[coordinator]
    F --> G[route_coordinator_node]
    G --> H[Send one daily_recipe_worker per day]

    subgraph Workers[Parallel recipe generation]
    H --> I[daily_recipe_worker]
        I --> J[RecipeAgent<br/>LLM agent: recipe generation]
        J --> K[RecipeAgent.generate_smoothie_plan(days=1)]
        K --> L[LLM structured output]
        L --> M{Nut-free check passes?}
        M -- no --> N[Retry locally up to 3x]
        N --> J
        M -- yes --> O[Return one SmoothieRecipe]
    end

    O --> P[raw_recipes += 1<br/>completed_workers += 1]
    P --> Q[duplicate_validation]

    Q --> R{Enough worker outputs yet?}
    R -- no --> S[END / wait for more workers]
    R -- yes --> T{Plan valid?}
    T -- no --> U{repair_attempts < max_retries?}
    U -- yes --> V[repair]
    U -- no --> W[END]
    V --> X[RecipeRepairAgent<br/>LLM agent: targeted repair]
    X --> Y[RecipeRepairAgent.regenerate_smoothie_async()]
    Y --> Z[Replace broken day(s) in smoothie_plan]
    Z --> Q

    T -- yes --> AA{nut_free enabled?}
    AA -- no --> AB[coach_email]
    AA -- yes --> AC[nut_validation]
    AC --> AD{Nut validation passes?}
    AD -- yes --> AB
    AD -- no --> U

    AB --> AE[CoachEmailAgent<br/>LLM agent: coach email]
    AE --> AF[Strip markdown from email fields]
    AF --> AG[render_html]
    AG --> AH[TemplateService -> smoothie_email.html]
    AH --> AI[Append coach signature]
    AI --> AJ[html_content]
    AJ --> AK[send_email]
    AK --> AL[EmailService]
    AL --> AM[SendGrid API]
    AM --> AN[END]
```

## What each stage does

### 1. Application startup
- `main.py` configures logging.
- It builds the LangGraph workflow with `build_graph()`.
- It starts execution with `graph.ainvoke(...)` and the initial workflow state.

### 2. Recipe generation
- `coordinator` starts the workflow.
- `route_coordinator_node` creates one `Send` task per day.
- `daily_recipe_worker` is the first LLM-backed stage and calls `RecipeAgent`.
- Each `daily_recipe_worker` calls `RecipeAgent.generate_smoothie_plan(...)` with a one-day payload.
- Each worker gets a randomized `name_style_hint` and daily theme instruction so outputs vary.
- If `nut_free` is enabled, the worker retries locally up to 3 times when the generated recipe still contains forbidden nut terms.
- Each successful worker returns one `SmoothieRecipe`, which is added to `raw_recipes`.

### 3. Duplicate validation
- `duplicate_validation_node` waits until the expected number of recipes is present.
- It validates:
  - missing recipes
  - schema issues
  - invalid days
  - missing names
  - missing or invalid ingredients or instructions
  - duplicate names
  - duplicate ingredient profiles
  - missing or out-of-range days
- If not all workers have finished yet, the graph stops at `END` for that pass and waits for the remaining worker nodes.

### 4. Repair loop
- If validation fails and retries remain, the graph routes to `smoothie_repair_node`.
- `smoothie_repair_node` is the second LLM-backed stage and calls `RecipeRepairAgent`.
- `RecipeRepairAgent` regenerates only the broken recipes identified by validation errors.
- The repaired plan is written back into `smoothie_plan` and loops into `duplicate_validation_node`.
- If the retry limit is reached, the workflow ends instead of looping forever.

### 5. Nut validation
- If `nut_free` is enabled and duplicate validation passes, `nut_validation_node` checks the full plan again for forbidden nut terms.
- If a nut violation is found, the workflow goes back through the repair path.

### 6. Email generation and delivery
- If the plan passes validation, `coach_email_node` calls `CoachEmailAgent`.
- `coach_email_node` is the third LLM-backed stage and calls `CoachEmailAgent`.
- `coach_email_node` strips markdown from the generated subject, greeting, body, quote, and closing.
- `html_render_node` renders `app/templates/smoothie_email.html`.
- The template appends the configured coach signature from `settings.email.coach_name`.
- `email_sender_node` sends the final email through `EmailService`.
- `EmailService` sends the message with SendGrid.

## LLM agent touchpoints

- `RecipeAgent`: generates each daily smoothie plan.
- `RecipeRepairAgent`: repairs only the recipes that failed validation.
- `CoachEmailAgent`: writes the coaching email after the plan is valid.
- `llm_service.py`: supplies the shared LLM client used by the agents.

## Key state fields

- `days`: number of smoothie days to generate
- `raw_recipes`: collected worker outputs
- `smoothie_plan`: validated final plan
- `validation_ready`: whether validation should decide the next step
- `validation_passed`: whether the plan passed validation
- `validation_errors`: list of validation issues
- `repair_attempts`: retry counter for repair loops
- `completed_workers`: count of worker completions
- `coach_email`: structured email content
- `html_content`: final rendered email body
- `email_status`: send result

## Main outcome

The project turns a set of user preferences into a multi-day smoothie plan, validates the plan, repairs it if needed, generates a coaching email, renders HTML, and sends the final email.
