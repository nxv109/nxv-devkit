# Drivers

How the walkthrough looks at the app and acts on it, per platform. The organizer runs the probe
(Step 1) and copies the platform's "For the brief" part into the persona's brief, with the real
ids filled in. Every platform gives the same four things: look, locate, act, logs.

Two rules hold for every driver:

- **An action that returns without an error proves nothing.** Only the next look shows whether the
  app received it.
- **Let the screen settle before reading it.** Look, and when the screen is still moving (a
  spinner, a transition), look again. Two looks that match are a settled screen.

## Web (a browser tool)

Needs a browser tool connected to the session: a Playwright MCP server, a Chrome DevTools MCP
server or Claude in Chrome. Without one the walkthrough is not runnable here: say so and name the
fix (connect one of them). A script per step is not a substitute, since the page state is lost
between steps.

Probe:

- The tool answers (open `about:blank`), and the target URL loads.
- Record the browser, the viewport and the URL. Set the viewport to the persona's "Uses" line
  (a phone persona: 390 px wide; a desktop one: 1440 px).
- Start state "fresh": a new profile or an isolated context with no cookies. "As found": the
  profile as it is.
- A URL whose host looks like production: confirm it in Step 2 before the first click.

For the brief:

- Look: take a screenshot of the viewport and open it.
- Locate: the page snapshot (accessibility tree) gives the reference of the element you already
  see. Do not read the snapshot to find links or controls the screenshot does not show; scroll and
  look instead.
- Act: click, type into one field, press a key, scroll, go back with the browser's back.
- Logs: the console messages and failed requests, read only after something broke.
- Count a page load after a click as part of that action, not as a new one.

## Mobile driver tools (Android and iOS)

When the session has a mobile automation tool connected (an MCP server or CLI such as
`agent-device` or `auto-mobile`), use it instead of raw `adb`. Such a tool types any script, waits
for the screen to settle, reads the element tree through an on-device helper, and can touch an iOS
simulator. Take its command and tool names from its own help or tool list at run time, never from
memory: they change between versions. Check that it supports the host OS before relying on it.

For the brief, map the tool's commands onto the same four things (look: its screenshot; locate:
its snapshot or element tree; act: its tap, type, swipe and back; logs: its log reader), and add:

- Prefer an element from the tree over coordinates; coordinates are the last resort and use the
  tree's units (device pixels on Android, points on iOS), never the pixels of a resized screenshot.
- A helper keyboard the tool installs on a real device has to be removed or switched back at the
  end of the run: check that the user's own keyboard works again.
- Capture check and start state follow the Android or iOS notes below.

## Android (adb)

The fallback when no mobile driver tool is connected. It works on any host with the platform
tools, with two limits: it types ASCII only, and it has no settle step of its own.

Find `adb`: on `PATH`, else `$ANDROID_HOME/platform-tools`, `$ANDROID_SDK_ROOT/platform-tools`, or
the `sdk.dir` line of the project's `local.properties`.

Probe:

```bash
adb devices -l                                        # state must be `device`
adb shell pm list packages | grep <package>           # installed?
adb shell dumpsys package <package> | grep versionName
adb shell getprop ro.product.model; adb shell getprop ro.build.version.release
adb shell wm size; adb shell wm density
```

- `unauthorized`: the user unlocks the device and accepts the USB debugging dialog. `offline`:
  replug or restart the emulator. Several devices: ask which, then pass `-s <serial>` on every call.
- A debug build often has its own package id (a suffix such as `.debug`): list both when both are
  installed and let the user pick in Step 2.
- Capture check: after Step 2, launch the app, take one screenshot and open it. An all-black
  picture means the build blocks screen capture (`FLAG_SECURE`, common in finance and health apps,
  often only in the release build). The walkthrough cannot see such a build: ask for one that
  allows capture (usually the debug build), else it is not runnable here.
- Start state "fresh" is `adb shell pm clear <package>`. It deletes all of that app's data on the
  device and cannot be undone: only after the user's yes in Step 2.
- The persona's data has accents or a non-Latin script: say before the run that raw `adb` will
  type it in ASCII, and offer a mobile driver tool instead.
- Ask the user to keep the device unlocked and awake for the run.

For the brief:

```bash
adb shell monkey -p <package> -c android.intent.category.LAUNCHER 1   # launch
adb exec-out screencap -p > <run folder>/NNN-name.png                 # look
adb exec-out uiautomator dump /dev/tty                                # locate: XML with bounds="[x1,y1][x2,y2]"
adb shell input tap <x> <y>                                           # act: tap the centre of the bounds
adb shell input swipe <x1> <y1> <x2> <y2> 300
adb shell input text 'abc'                                            # one field; %s for a space
adb shell input keyevent KEYCODE_BACK                                 # also KEYCODE_ENTER, KEYCODE_DEL
adb shell dumpsys input_method | grep mInputShown                     # is the keyboard up?
adb shell dumpsys activity activities | grep -E "ResumedActivity"     # still in the target app?
adb logcat -b crash -d -t 50                                          # logs, after a crash
```

- Act and look in one command, with a short pause between them, so a message that shows for two
  seconds is on the picture: `adb shell input tap <x> <y> && sleep 1 && adb exec-out screencap -p >
  <file>`. Read the tree only after the screen has settled; a dump taken right after a tap can
  describe the screen before it.
- Coordinates come from the UI tree, in device pixels. The screenshot you open may be scaled
  down, so a position read off the picture has to be scaled back by `wm size`; expect tool misses
  when you do that.
- If `uiautomator dump /dev/tty` prints no XML, dump to a file and read it:
  `adb shell uiautomator dump /sdcard/ui.xml` then `adb exec-out cat /sdcard/ui.xml`.
- A sparse tree (a WebView, a game, a cross-platform canvas) has no bounds for what you see:
  work from the screenshot and scale the coordinates.
- `input text` types ASCII only. Type the closest ASCII form and list it under "Not judged".
  Never count it as a finding.
- The keyboard covers the lower part of the screen, and a tap there lands on a key. When
  `mInputShown=true` and the control you need is under it, press `KEYCODE_BACK` once to hide it:
  a tool step, not an action. With the keyboard down, `KEYCODE_BACK` leaves the screen, so check
  first.
- A black screenshot means the screen blocks capture (a payment or password screen): list it under
  "Not judged".
- Never press `KEYCODE_HOME` and never open another app.
- Sweep extras, only when the brief allows them, each put back afterwards:
  rotation `adb shell settings put system accelerometer_rotation 0` then
  `adb shell settings put system user_rotation 1` (back: `user_rotation 0`,
  `accelerometer_rotation 1`); dark mode `adb shell cmd uimode night yes` (back: `night no`, or
  `night auto` when that was the state before).

Shells on Windows:

- Git Bash rewrites arguments that start with `/` into Windows paths. Put `MSYS_NO_PATHCONV=1` in
  front of every `adb` call that names a device path (`/dev/tty`, `/sdcard/...`).
- In Windows PowerShell `>` re-encodes binary output and breaks the PNG. Run the screenshot line
  from Git Bash, or capture on the device and pull the file:
  `adb shell screencap -p /sdcard/s.png` then `adb pull /sdcard/s.png <file>`.

## iOS

`xcrun simctl` (macOS only) can boot a simulator, launch an app and take a screenshot, but it
cannot touch the screen or read the element tree. A walkthrough needs a mobile driver tool (above)
or `idb` (`idb ui tap`, `idb ui text`, `idb ui swipe`, `idb ui describe-all`; confirm with
`idb ui --help`). These reach the app through a test runner that is built on first use, so the
first launch is slow. With no such tool the walkthrough is not runnable here: say so and stop. A
real iPhone also needs a signed runner and a trusted, paired device; follow the tool's setup.

Probe:

```bash
xcrun simctl list devices booted
xcrun simctl listapps booted | grep <bundle id>
```

For the brief: launch, look, locate and act through the tool, with the same rule as elsewhere: the
element tree turns what you see into a target and is never read to learn what the app offers.
`xcrun simctl ui booted appearance dark` is the dark mode extra (back: `light`). Start state
"fresh" is uninstalling and reinstalling the build on the simulator, or the tool's own reset, only
after the user's yes.
