# Releasing Drive-In on the Roku Channel Store

## One time: the signing key

Store packages are signed with a key that lives on a Roku. **If the key is lost, the channel can never
be updated**, so keep both halves of the backup below.

1. On a Roku in developer mode: `telnet ROKU_IP 8080`, then type `genkey`. It prints a **password** and a
   **DevID**. Put the password in your password manager (never in the repo or a file here).
2. Run `npm run package -- ROKU_IP` once. The signed `.pkg` is copied to
   `~/.config/columbiafoundry/roku/`. **That .pkg plus the password is the key backup**: back the folder up
   like the Google Play key.
3. A different Roku (or the same one after a factory reset) gets the key back with
   `npm run package -- ROKU_IP --rekey ~/.config/columbiafoundry/roku/drive-in-X.Y.Z.pkg`.

## Each release

1. Merge to `main`, pull, and bump `roku/manifest` + `package.json` (they must match).
2. `npm test`, `npx bsc`, `npm run cert` (Roku's static analysis; see the script for the one-time install).
3. Test on the TV: `npm run deploy -- ROKU_IP`. Watch the debug log (`nc ROKU_IP 8085`) for
   `AppLaunchComplete` and for errors.
4. `npm run package -- ROKU_IP` → `build/release/drive-in-X.Y.Z.pkg`.
5. Developer Dashboard → the Drive-In channel → *Package upload*. Set the **minimum firmware to
   15.1.0** (RSG 1.3 needs it) → run *Static Analysis* and
   *Channel Behavior Analysis* there too → submit. The checklist is
   [store-checklist.md](store-checklist.md).
