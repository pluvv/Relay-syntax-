# RELAY interface direction

## Product identity

RELAY is a field-operations and accountability system. It is not a generic AI assistant, chatbot, or analytics dashboard. Its primary objects are reports, sites, work stages, evidence, decisions and hand-offs. The command-centre visual is an interface metaphor for a coordinated operations network; it does not imply an autonomous agent or live voice model.

## Home experience

The default route opens the RELAY command centre rather than the operations register. It uses an original abstract energy-core illustration: a luminous central lens, electric-blue optics, warm-gold counter-orbits, a luminous central lens, rotating instrument rings and state-driven illumination. It is not a reproduction of a film character, logo or asset.

The presence is static at rest. It animates briefly only during a command interaction. The presence has four states:
- **Standby:** restrained orbital movement.
- **Receiving command:** brighter electric-blue pulse.
- **Routing request:** accelerated amber analysis treatment.
- **Response ready:** a short, brighter response state.

The animation is decorative feedback for the local command-routing interaction. It is not a speech visualiser and does not indicate that a voice service or generative model is running. The interface respects `prefers-reduced-motion`.

## Command console and honest capability boundaries

The home screen has a text command console for deterministic navigation to existing modules: cases, geographic intelligence, work orders and coordination, notifications, and public intake. It does not generate operational conclusions, alter records, or take consequential actions. Requests outside the supported navigation intents receive a clear capability explanation.

The console supports browser-native speech output (enabled by default, user-toggleable) and optional microphone speech recognition where the browser supports it and the user grants permission. Voice is a restrained low-pitch, measured system voice using the browser's installed English voice; it is not a reproduction of any film character or actor. These browser speech APIs do not provide a guaranteed voice identity. The command console remains deterministic navigation, not generative conversation. Do not imply that voice commands are free-form AI reasoning or that SENTINEL takes consequential actions.

## Navigation model

The **Explore** pop-up is the module switcher:
1. Operations desk — cases, workflow and coordination.
2. Public intake — public report submission.
3. SENTINEL — select a case in the operations desk to inspect its explainable investigation leads.
4. Geographic intelligence — recorded coordinates and proximity.
5. Work orders — ownership, assignment and due actions.
6. Staff and hand-offs — team directory, workload and coordination.
7. Evidence and verification — open a case to inspect attachments and verification.
8. Notifications — staff inbox and operational hand-offs.

The operations desk remains a separate workspace and retains the existing API-backed workflows. The home-screen return control takes operators back to the command centre. Deep links into case-specific sections must not imply a case has been selected when it has not.

## Operational visual language

- **Editorial register:** warm mineral paper, charcoal ink, quiet olive and clay status colours in the operations register; deep midnight blue, electric cyan and warm gold in the command-centre presence, hairline dividers, restrained type hierarchy.
- **Operational density:** compact registers, clear identifiers, timestamps, locations and status labels. Whitespace separates work areas rather than decorating empty cards.
- **Field-oriented vocabulary:** intake, site register, service flow, case record, hand-off, verification. Avoid assistant-centric labels and AI marketing copy.
- **No fabricated geography:** a map uses only recorded, reviewable coordinates.
- **No decorative controls:** every visible control should work, or be clearly presented as a non-interactive mark.
- **Human decisions remain visible:** suggestions are labelled as leads; confirmations and dismissals require a rationale; status changes leave an audit record.

## Accessibility and verification

The command centre supports keyboard submission, an Escape-to-close navigation pop-up, contained Tab and Shift+Tab focus, focus restoration on close, visible focus styling, responsive narrow-screen layout and reduced-motion preferences. Browser end-to-end checks cover the home screen, command routing, pop-up navigation, mobile overflow and existing operations flows. A full WCAG contrast, screen-reader and keyboard audit remains outstanding.

## Current boundary

The command centre uses a distinct midnight-blue, electric-cyan and warm-gold SENTINEL presence. It remains still at rest and animates only during interactions. The operations register retains its quieter mineral-paper field-register palette. The command centre is an interactive navigation surface, not a replacement for the operations desk. The presence is a custom CSS instrument illustration, not an embedded image. The deterministic console is intentionally limited until real conversational services are implemented and independently tested.


## SENTINEL conversation boundary

Free-form messages use the authenticated backend conversation endpoint and a provider configured only on the API host. The provider key is never shipped to the browser. The model has no function tools, no live case/evidence/staff context and no write permissions. It cannot create, assign, verify or update operational records. Conversation history is transient in the browser. AI-generated guidance remains advisory and must be checked against RELAY's source records.
