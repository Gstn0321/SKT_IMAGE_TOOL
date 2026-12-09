# Assignment 5 immutable baseline (frozen before AI A implementation)

Original task 3 commit: `2f1e42c92966dd78569586df2b06739376c474e1`.
Source: https://github.com/Gstn0321/SKT_IMAGE_TOOL/commit/2f1e42c92966dd78569586df2b06739376c474e1

Feature: durable template storage and restore, including reload and invalid-import safety.

Shared limits (same for AI A / AI B): **60 minutes active work per AI**; **15 user prompt submissions per AI**. Do not include automated tool invocations as user prompts. Work time must be externally measured, not inferred from commit times. No unmeasured totals should be invented.

First instruction (same for both AI sessions):

> Improve exactly one feature in Frame Studio v11: template storage and restoration reliability under real-browser localStorage, reload, JSON import and storage failure. Preserve image editing, export and existing template JSON v1. Run only the frozen T05-F01..F10 acceptance tests without deleting, weakening or modifying expected values. Shared limits: 60 minutes of actively measured work and 15 user prompt submissions for each AI. AI A must stop after an intentionally incomplete intermediate implementation, save a versioned handoff with seven fields and test results; AI B receives only repository plus handoff, fixes remaining defects, reruns the exact tests and documents results. A must not claim B work.

The ten tests below are frozen. No deletion, relaxation or expectation replacement permitted. Test artifact: `evidence/fixed-tests.json`.

| ID | User input/action | Observable expectation |
|---|---|---|
| T05-F01 | Create a solid-background template named 카드A with words 안녕하세요 | One template appears with name 카드A and data.words=안녕하세요 |
| T05-F02 | After creating 카드A reload the same http-origin page | One saved 카드A remains and loading restores 안녕하세요 |
| T05-F03 | Create 카드A then change words to 수정완료, update selected template and reload | CardA has words 수정완료 after reload |
| T05-F04 | Create 카드A, delete it and reload | CardA count is zero after reload |
| T05-F05 | Create 카드A, 카드B and 카드C with separate names | Three items with three different nonempty IDs |
| T05-F06 | Import valid version 1 JSON containing one valid template JSON복원 | JSON복원 appears and can load its saved text |
| T05-F07 | With 카드A saved, import malformed JSON text { | Visible error and stored 카드A unchanged |
| T05-F08 | With 카드A saved, import {"version":1,"templates":[{}]} | Visible error and stored 카드A unchanged |
| T05-F09 | With 카드A saved, import valid JSON having two templates with the same id | Visible error and stored 카드A unchanged |
| T05-F10 | With 카드A saved, simulate localStorage.setItem throwing QuotaExceededError and attempt to create 카드B | Visible save error and stored 카드A unchanged |

Status: frozen before the implementation work begins. Prior task 3 tests/test-results.json (26 results) are NOT the T05 frozen tests.
