# Drive-In — testing on a Roku

How to put Drive-In on a Roku box and try it with a prepared USB drive.

## Before you go

- [ ] The USB drive has been prepared: it has a hidden `.drivein` folder
      (`python3 prep/drivein_prep.py /run/media/$USER/<drive>`).
- [ ] Eject the drive from the PC: eject in Dolphin, or
      `udisksctl unmount -b /dev/sdX1`. Don't just pull it out.
- [ ] The Roku has a **USB port** (Roku Ultra, many Roku TVs). Streaming Sticks and most
      Express models don't.

## 1. Turn on developer mode (once per Roku)

1. On the Roku remote press:
   **Home ×3, Up ×2, Right, Left, Right, Left, Right**
2. Write down the **IP address** shown on screen: `_______________`
3. Choose **Enable installer and restart**.
4. Accept the agreement and **set a password**. It's only for installing apps.
   Keep it somewhere safe; it isn't saved on the PC.

## 2. Install Drive-In

The Roku must be on the same network as the PC.

**Option A: from the PC terminal** (asks for the password)

```
cd /mnt/devplex/DriveIn
npm run deploy -- <ROKU_IP>
```

To install on several Rokus at once: `npm run deploy -- <IP1> <IP2> <IP3>`

**Option B: from a web browser**

1. Open `http://<ROKU_IP>`
2. Log in as user `rokudev` with your password.
3. Upload `/mnt/devplex/DriveIn/build/drive-in.zip` and press **Install**.

The app opens on the TV straight away. Later it's at the end of the channel list.

## 3. Plug in the drive

Plug the USB drive into the Roku. Drive-In finds it by itself within a couple of seconds.

| Message on screen | Meaning |
|---|---|
| plug in the movie drive | no USB drive found |
| this drive hasn't been prepared yet | run prep on it at home |
| the library on this drive can't be read | run prep again |

## 4. What to test

- [ ] **Play a movie.** Picture and sound start, and fast-forward and rewind work.
- [ ] **Resume.** Press Back halfway through, open the movie again: it offers *resume*.
- [ ] **Continue watching.** That movie shows up in the first row on Home.
- [ ] **TV episodes.** Play The Tick episode 1, skip near the end: episode 2 starts by itself.
- [ ] **Search.** Try "vin diesel", "1982", or part of a title.
- [ ] **A–Z rail.** In Movies, press Right from the last column, pick a letter, press OK.
- [ ] **Settings.** Switch the accent colour: tron aqua, mclaren, ferrari, lambo.

Write down anything odd: which screen, which button, what happened.

## Remote control in Drive-In

| Button | Does |
|---|---|
| Arrows / OK | move / select |
| Back | previous screen (from the top bar: leave the app) |
| Up from the first row | top bar: home · movies · tv · search · settings |
| ⏪ / ⏩ in a grid | jump to the previous / next letter |

## If something goes wrong

On the PC, show the Roku's debug log while you reproduce the problem:

```
nc <ROKU_IP> 8085
```

## Good to know

- Only **one** sideloaded app can be on a Roku at a time. Installing another replaces it.
- The app stays installed through restarts. A factory reset or turning off developer mode
  removes it.
- Watch progress (resume points) is stored on the Roku, not on the drive.
