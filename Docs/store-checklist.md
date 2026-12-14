# Roku Channel Store checklist

How Drive-In meets Roku's certification criteria
([criteria](https://developer.roku.com/dev/docs/certification),
[tests](https://developer.roku.com/dev/docs/cert-tests)). Re-read those pages before each submission:
Roku updates them twice a year.

| Requirement | Drive-In | Status |
| --- | --- | --- |
| Launch beacon: `AppLaunchComplete` when the first screen is fully drawn | `MainScene.launched()`: fired once, on the movies grid, the start screen (no usable drive), or playback started by a deep link | done; confirm in the TV debug log |
| Dialog beacons (login/EULA dialogs before home) | no dialogs before home | n/a |
| Deep linking (`contentId` + `mediaType`, at launch and while running) | `main.brs` passes `args` / `roInput` to `MainScene.deepLink`. `contentId` is the item key from library.json. movie / episode / shortFormVideo play at once (resuming); series opens the show. Without a drive, the link opens the demo library (the submission's deep-link test uses `a0bae6781ddc`, a drive movie; with no drive an unknown key plays the first demo film) | done; test with Roku's Deep Linking Tester |
| Back exits from the first screen | start screen: Back leaves; nav bar: Back leaves | done |
| No crash with no network / no drive | start screen with setup panel; watches for the drive | done |
| Ads (RAF), purchases (Roku Pay), sign-in | none | n/a |
| Instant Resume (4.14) | only for apps over 5 M streamed hours a month | n/a |
| Voice keyboard for email/PIN/password | no such fields; search uses the voice keyboard anyway | done |
| Reviewer can see the app working without our USB drive | "watch the demo films" on the start screen (5 public-domain films streamed from the Internet Archive; `tools/demo/`) + review notes + screen recording | demo done; notes and recording to do |
| Static Analysis tool clean | `npm run cert` (needs Java 25+; picks the newest JDK itself) | done 0.12.1: only the dialog-beacon reminder is left, and it doesn't apply |
| RSG 1.3 (required from Oct 1 2026) | `rsg_version=1.3` in the manifest; **set minimum firmware 15.1.0 when uploading the package** | manifest done; firmware at upload |
| Memory monitoring | `main.brs`: memory warning events → `MainScene.lowMemory` drops cached tab screens | done |
| Channel Behavior Analysis (launch time, deep links) | run in the Developer Dashboard | to do |
| Store listing: name, description, category, poster art, screenshots, privacy policy URL, support contact | | to do |
| Signed package with a backed-up key | `npm run package`, [release.md](release.md) | done (needs `genkey` once) |
