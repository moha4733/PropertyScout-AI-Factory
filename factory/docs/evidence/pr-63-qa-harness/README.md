# PR #63 QA harness (evidence, not production code)

These five files were used on 15 Dec 2026 to check acceptance criteria 5 and 6 of Issue #62 without Expo, a phone, a network or a database. They are archived so the QA result can be reproduced. They are not part of the application and are not run by CI.

| File | Role |
|---|---|
| `build.js` | Bundles the real `ContactScreen.js` with esbuild and swaps three imports for local stand-ins |
| `rn-stub.js` | Minimal stand-in for `react-native` (host elements only) |
| `safe-stub.js` | Stand-in for `react-native-safe-area-context` |
| `interests-mock.js` | In-memory stand-in for the `submitInterest` service. It records calls and never opens a network connection |
| `ui-checks.cjs` | Six behavior tests run explicitly with `node --test` and `react-test-renderer`. The name is deliberately not `*.test.cjs`, so a bare `node --test` in the repository does not pick it up |

## Reproduce

Use a scratch directory outside the repository, never the original PropertyScout repository or database.

1. Copy `application/src/screens/ContactScreen.js` and `application/src/utils/*` at the commit under test into `<scratch>/application/src/...`.
2. Copy these five files into `<scratch>/harness/`.
3. In `<scratch>`, run `npm install react@18.3.1 react-test-renderer@18.3.1 esbuild@0.25.0`.
4. In `<scratch>/harness`, run `node build.js`, then `node --test ui-checks.cjs`.

## Result recorded

- PR head `5eecd9693e6f865fa04348ecae9d048a2da14bac`: 6 of 6 tests passed.
- The same tests against the base `ContactScreen.js` (`f4ffb1b`): 1 passed, 5 failed, so the harness does detect the missing behavior.

## Limits

The harness checks logic and the order of elements. It does not check layout, styling, Expo or Metro bundling, or a real phone.
