# Smoothie AI Generator Flow Chart

This version is written for non-technical users and shows the project at a high level.

```mermaid
flowchart TD
    A[Start] --> B[User provides preferences]
    B --> C[System creates a 7-day smoothie plan]
    C --> D[System checks the plan for quality and safety]
    D --> E{Plan good enough?}
    E -- No --> F[Fix the weak recipes and try again]
    F --> D
    E -- Yes --> G[Write a friendly coaching email]
    G --> H[Format the email into a polished HTML page]
    H --> I[Add the coach signature]
    I --> J[Send the email to the user]
    J --> K[Done]
```

## Plain-English Summary

- The app takes the user's smoothie preferences and goals.
- It generates a full week of smoothie recipes.
- It checks the recipes for quality, nutrition, and safety.
- If something looks off, it fixes the problem and checks again.
- Once the plan is good, it creates a coaching email.
- The email is turned into a polished layout and sent out.

## What the user receives

- A 7-day smoothie plan
- A friendly personalized coaching email
- A final email with the coach's name and the full recipe list

## Main idea

The system keeps improving the smoothie plan until it is ready to send.
