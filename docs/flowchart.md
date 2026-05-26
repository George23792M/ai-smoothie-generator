# Smoothie AI Generator Flow Chart

This document shows the end-to-end application flow, from startup to email delivery.

For a simpler version for non-technical users, see [flowchart_non_technical.md](d:/llm-projects/smoothie-ai-generator/docs/flowchart_non_technical.md).

```mermaid
flowchart TD
    A[main.py] --> B[build_graph()]
    B --> C[Compiled LangGraph]
    C --> D[graph.ainvoke(initial state)]

    D --> E[START]
    E --> F[coordinator]
    F --> G[route_coordinator_node]
    G --> H{{Parallel workers for each day}}

    H --> I[daily_recipe_worker]
    I --> J[RecipeAgent]
    J --> K[OpenAI structured output]
    K --> L{Nut-free recipe check}
    L -- fail --> M[Local worker retry up to 3x]
    M --> J
    L -- pass --> N[raw_recipes += 1]
    N --> O[duplicate_validation]

    O --> P{validation_ready?}
    P -- no, not all worker outputs yet --> Q[END / wait]
    P -- yes --> R{validation_passed?}
    R -- yes --> S[nut_validation if enabled]
    R -- no --> T{repair attempts < max_retries?}
    T -- yes --> U[repair]
    T -- no --> V[END]

    U --> W[RecipeRepairAgent]
    W --> X[OpenAI structured output]
    X --> Y[updated smoothie_plan]
    Y --> O

    S -- pass --> Z[coach_email]
    S -- fail --> U

    Z --> AA[CoachEmailAgent]
    AA --> AB[OpenAI structured output]
    AB --> AC[coach_email cleaned of markdown]
    AC --> AD[render_html]
    AD --> AE[TemplateService]
    AE --> AF[smoothie_email.html]
    AF --> AG[coach signature appended]
    AG --> AH[html_content]
    AH --> AI[send_email]
    AI --> AJ[EmailService]
    AJ --> AK[SendGrid API]
    AK --> AL[END]
```

## What each stage does

### 1. Application startup
- `main.py` configures logging.
- It builds the LangGraph workflow with `build_graph()`.
- It starts execution with `graph.ainvoke(...)` and the initial workflow state.

### 2. Recipe generation
- `coordinator` starts the workflow.
- `route_coordinator_node` creates one `Send` task per day.
- Each `daily_recipe_worker` calls `RecipeAgent.generate_smoothie_plan(...)`.
- Each worker gets a randomized `name_style_hint` so recipe titles vary more.
- Nut-free workers retry locally up to 3 times if a generated recipe still contains forbidden nut terms.
- The agent uses the `smoothie_plan.md` prompt and returns one structured `SmoothieRecipe`.

### 3. Validation
- `duplicate_validation_node` waits until the expected number of recipes are present.
- It validates:
  - missing recipes
  - schema issues
  - invalid days
  - missing names
  - missing ingredients or instructions
  - duplicate names
  - duplicate ingredient profiles
  - missing or out-of-range days
- If `nut_free` is enabled, `nut_validation_node` runs after duplicate validation and blocks nut-containing plans.

### 4. Repair loop
- If validation fails and retries remain, the graph routes to `smoothie_repair_node`.
- `RecipeRepairAgent` regenerates only the broken recipes.
- The repaired plan loops back into `duplicate_validation_node`.

### 5. Email generation and delivery
- If validation passes, `coach_email_node` calls `CoachEmailAgent`.
- `coach_email_node` strips leftover markdown from the generated email fields.
- `html_render_node` renders `app/templates/smoothie_email.html`.
- The template appends the configured coach signature from `settings.email.coach_name`.
- `email_sender_node` sends the email through `EmailService`.
- `EmailService` sends the final message with SendGrid.

## Key state fields

- `days`: number of smoothie days to generate
- `raw_recipes`: collected worker outputs
- `smoothie_plan`: validated final plan
- `validation_ready`: whether validation should decide the next step
- `validation_passed`: whether the plan passed validation
- `validation_errors`: list of validation issues
- `repair_attempts`: retry counter for repair loops
- `name_style_hint`: randomized recipe title guidance for each worker
- `coach_email`: structured email content
- `html_content`: final rendered email body
- `email_status`: send result
- `coach_name`: configured signature added during HTML rendering

## Main outcome

The project turns a set of user preferences into a multi-day smoothie plan, validates the plan, repairs it if needed, generates a coaching email, renders HTML, and sends the final email.
