<h1 align="center">VPX Screen Manager (Ltek)</h1>

<p align="center">
  <img src="screenshots/logo.png" alt="VPX Screen Manager" width="128">
</p>

<p align="center">
  <strong>Get every screen of your VPX 10.9 vPin showing the right thing, and the DMD exactly where it belongs</strong><br>
  Which monitor shows the backglass, FullDMD and topper, for all tables or one. Where the DMD sits in each table's
  FullDMD video or picture, found for you. The settings that would put a window or a DMD in the wrong place, listed
  with a fix. In your browser, for VPX's own front end and PinUP Popper. NO ini editing required.
</p>

<p align="center">
  <a href="https://github.com/Ltek/vpx-screen-manager/raw/release-files/vpx-screen-manager-latest.zip"><strong>⬇️ Download the Windows portable ZIP</strong></a>
  · no Python needed · <a href="https://github.com/Ltek/vpx-screen-manager/tree/release-files">all files</a>
</p>

Formerly **VPX DMD Fitter**. A companion to the [VPX Migration Wizard](https://github.com/Ltek/vpx-migration-wizard) and
the [MediaLoop](https://github.com/Ltek/vpx-medialoop) plugin.

---

### ✨ Highlights

- 🖥️ **Screens at a glance**: your monitors drawn left to right, each labeled with what it shows, down to the media file for the table you pick
- 🔀 **Screen Swapper**: set your screen defaults, or put the FullDMD on the backglass monitor (or the other way round) for one table
- 📋 **Inspect first**: **Blank screens** lists every table with a screen showing nothing, in the menu and while playing; choose your front end (PinUP Popper or VPX 10.9's own), then every table as Problem, Review or Healthy; a row opens to what shows where and when, (Popper's default media counts as missing), and **Fix selected** does every fix the app can make for the tables you tick, after you see the list
- 🕹️ **PinUP Popper screens** drawn inside your monitors, with the ones Popper keeps on during play
- 👀 **What Shows Where & When**: what each screen shows in the PinUP Popper menu, in VPX's table selector and while the table runs, with blank and default screens marked
- 🎞️ **MediaLoop per table**: see which tables use VPX MediaLoop and which could, switch it on or off per window, pick the videos and pictures it plays on each window, give each one a run time (seconds, to its end, stay, random, loop, once), shuffle, crossfade, and show it instead of the table's B2S or PuP pack only where you say so
- 📜 **Last run**: which monitor each window really opened on and which files were missing, read from VPX's log
- 🧪 **New Inspect and Files** (trial): Compact and Full views, and every file as a picture
- 🗂️ **Media Map**: every table against every media type for your front end: its own file, one you can copy, or blank. Click a cell to fix it, or copy many at once after approving the list
- 🎯 **DMD position found for you**: scans your tables and measures each one's own FullDMD video or picture, whatever its shape
- 🎞️ **PuP packs, Popper media and backglass (B2S) art** are all measured
- ✋ **Adjust by hand** on a large picture: drag, resize or draw the DMD box, arrow keys, per-edge nudges
- 🩺 **Health**: tables whose screens would show the wrong thing (10.8 window settings, FullDMD on the wrong screen, a DMD window too small, the wrong plugin on top, a PuP screen with nothing to show, a broken `.nix`), with **Show** and **Fix**
- 🛡️ **Safe**: scanning changes nothing, every file is backed up first, and **Undo** takes back only what the app wrote
- ▶️ **Launch** any table in VPX 10.9 from the page to check it
- 💾 **Remembers** your filters, choices and settings
- 🔄 **One-press update** from the page

---

## 📚 Table of Contents

- [Screenshots](#-screenshots)
- [Quick install](#-quick-install-5-minutes)
- [Inspect](#-inspect)
- [Editor](#%EF%B8%8F-editor)
- [New Inspect and Files](#-new-inspect-and-files-trial)
- [Media Map](#%EF%B8%8F-media-map)
- [DMD Position](#-dmd-position)
- [Setup](#%EF%B8%8F-setup): folders, MediaLoop, changes, updates
- [Safe by default](#%EF%B8%8F-safe-by-default)
- [What you need](#-what-you-need)
- [Command line](#%EF%B8%8F-command-line)
- [Notes](#-notes)
- [Credits](#credits)

---

## 📸 Screenshots

The screenshots show a made-up vPin.

<table>
  <tr>
    <td width="50%" valign="top">
      <a href="screenshots/all-tables.png"><img src="screenshots/all-tables.png" width="100%" alt="Inspect: the front end chosen, a row opened with what shows where and when and the fix for each gap"></a><br><sub>Inspect: status dots, a column per kind, one row opened (made-up tables)</sub>
    </td>
    <td width="50%" valign="top">
      <a href="screenshots/table.png"><img src="screenshots/table.png" width="100%" alt="Editor: everything about one table"></a><br><sub>Editor: one table, its health, screens and Undo</sub>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <a href="screenshots/medialoop.png"><img src="screenshots/medialoop.png" width="100%" alt="MediaLoop: what plays on each window, with run times"></a><br><sub>MediaLoop in the Editor: on or off per window, and a run time for each file (made-up media)</sub>
    </td>
    <td width="50%" valign="top">
      <a href="screenshots/what-you-see.png"><img src="screenshots/what-you-see.png" width="100%" alt="What Shows Where and When: each screen in the Popper menu, VPX's table selector and during play"></a><br><sub>What Shows Where & When: each screen in the menus and during play</sub>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <a href="screenshots/blank-screens.png"><img src="screenshots/blank-screens.png" width="100%" alt="Blank screens: every table with a screen showing nothing"></a><br><sub>Blank screens: each table's screens in the menu and while playing (made-up tables)</sub>
    </td>
    <td></td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <a href="screenshots/overview.png"><img src="screenshots/overview.png" width="100%" alt="Overview, Files view: a thumbnail of every table's files, 10.9 and Popper"></a><br><sub>Overview, Files view: every table's files with thumbnails (made-up tables)</sub>
    </td>
    <td></td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <a href="screenshots/media.png"><img src="screenshots/media.png" width="100%" alt="Media Map: every table against every media type"></a><br><sub>Media Map: each table's media for your front end (made-up tables)</sub>
    </td>
    <td width="50%" valign="top">
      <a href="screenshots/media-editor.png"><img src="screenshots/media-editor.png" width="100%" alt="Editor, Media: a row per type, one opened with previews and copy"></a><br><sub>Editor, Media: a row per type, one opened to preview and copy (made-up media)</sub>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <a href="screenshots/media-replace.png"><img src="screenshots/media-replace.png" width="100%" alt="Editor, Media: a name that is taken offers Replace, and the old file is kept"></a><br><sub>Editor, Media: copy between the boxes; when the name is taken, Replace keeps the old file</sub>
    </td>
    <td width="50%" valign="top">
      <a href="screenshots/dmd-position.png"><img src="screenshots/dmd-position.png" width="100%" alt="DMD Position: each table's media with the new DMD in red"></a><br><sub>DMD Position: each table's media with the new DMD in red</sub>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <a href="screenshots/large-picture.png"><img src="screenshots/large-picture.png" width="100%" alt="The large picture: move and resize the DMD by hand"></a><br><sub>The large picture: move and resize the DMD by hand</sub>
    </td>
    <td width="50%" valign="top">
      <a href="screenshots/health.png"><img src="screenshots/health.png" width="100%" alt="Show: a problem drawn on your screens, with Fix"></a><br><sub>Show: a problem drawn on your screens, with Fix</sub>
    </td>
  </tr>
</table>

---

## 🚀 Quick install (5 minutes)

1. [Download the ZIP](https://github.com/Ltek/vpx-screen-manager/raw/release-files/vpx-screen-manager-latest.zip). It
   holds one folder, `vpxscreenmanager`.
2. Copy that folder to the vPin, for example to `C:\vPinball\vpxscreenmanager`.
3. Double-click **`run_screen_manager.bat`**. A page opens in your browser.
4. Look at **Setup**: the folders are filled in by themselves, and each says whether it was found.

The page is the app: there is no other window. **Stop** at the top stops it, and it also stops by itself a few minutes
after you close the page.

---

## 📋 Inspect

The app opens here. First choose the front end you start your tables from: **PinUP Popper** or **VPX 10.9's own
front end** (remembered). The media check then looks only at what that one shows, and each table is a **Problem**
(something does not work as set), **Review** (it lacks media for your front end) or **Healthy**. The checks run by
themselves at start and their results are kept for the next start; **Check again** runs them anew. After a change
anywhere in the app, that table's row is checked again.

- **Show**: Problem, Review and Healthy, with counts; pick any of them together.
- **Kind**: Screens and layout, MediaLoop, your front end's menu media, Playing media; pick one or more.
- **Search** by table name.
- Each table is one row: a dot for its status (red a problem, yellow something missing, green fine), then a column
  each for **Screens / Layout**, **MediaLoop settings** (MediaLoop set up in a way that will not show), your front
  end's **menu** and **Playing**, with a red chip for problems and a yellow one for what is missing. Open it (**▸**, one row at a time) for the details:
  - each problem, tagged with its kind, with **Show** to see it drawn on your screens
  - **What shows where and when**, one column per monitor: your front end's menu (while you choose and load a table)
    and **Playing**. For Popper, a screen with no file of its own is **Missing**, and one where Popper shows its
    **Default media** counts as missing too. While playing, every monitor should be drawn by VPX (the table's B2S
    backglass, a PuP pack, its own screen or MediaLoop): a window nothing draws, or that shows only the plain DMD, is
    missing. **Show … too** adds the other front end's menu row. Gaps with no screen of their own (Popper's Loading
    video, for example) are listed under the grid.
- **Blank screens** (one click) lists only the tables with a screen that shows nothing, one row per table, with a
  **Menu** and a **Playing** column for each monitor. Each says what the screen shows (a file name, B2S backglass, PuP
  pack, MediaLoop, Table) or **\<blank\>**, **\<popper default\>** or **\<live DMD only\>**. Click one of those to open
  the table in the Editor at that type.
- **Fix selected**: tick tables (or **Select all shown**), then **Fix selected** lists every fix the app can make for
  them: the screen fixes, copies from the side that has a file, MediaLoop put first where it has the file but another
  plugin wins, and switching MediaLoop on. Untick what you do not want, then **Fix these**. Each file is backed up
  first, nothing is overwritten, and each table's Undo takes its change back. Media no side has yet is added in the
  Editor.
- **Edit** opens the table in the Editor. Inspect only shows; changes are made in the Editor or with Fix selected.

**Recommended:** let VPX draw every monitor while a table plays, and do not keep Popper's own screens on during play.
VPX then owns each screen, MediaLoop lets you choose the files per table, and nothing sits over a VPX window.

**Problem** means something does not work as set: a screen check below, or MediaLoop set for a window where it will
not show (a file not found, a run time it would not read, the B2S backglass, a PuP pack or the table's own screen
drawing the window, MediaLoop switched off). A monitor you do not have is not checked.

The screen checks (**Show** draws your screens with the problem one marked in red, with **Fix**, **Adjust the DMD** and
**Launch**):

| Finds | Fix |
|---|---|
| A table `.ini` that draws the backglass or FullDMD inside the playfield | Puts them back on your screens |
| A table `.ini` that names a screen the 10.8 way, so that window opens on the playfield | Removes those lines |
| A FullDMD that a table puts on the backglass or playfield screen (a swap is left alone) | Puts it back on your FullDMD screen |
| A DMD window smaller than its screen, which puts the DMD in the wrong place | Makes it the whole screen |
| Another plugin drawing over a PuP pack | Puts the PuP pack first |
| A PuP pack or the B2S drawing over a table's own DMD screen (its `.nix`, a VPMU game's LCD) | Puts the table's own screen first |
| Two plugins with the same priority | Choose in VPX (F12) |
| A PuP screen that is on but has nothing to show | Shows the B2S backglass instead, when the pack hides it; else add the files |
| A `.nix` layout VPX will not load | Repairs the safe cases |
| A VPMU game with no DMD because its `.nix` is for another screen size | Writes a matching one |
| A DMD position on the FullDMD video for a table that shows its own screen (its `.nix`) | Takes it out |
| Popper starting VPX with other settings, or keeping a screen on over a VPX window | Change it in Popper |
| Backglass art with no place for the DMD | Apply it under DMD Position |


---

## 🖥️ Editor

Everything about one table, and where it is changed. The picker at the top starts empty (**Select Table**); pick a table
there, or use **Edit** on Inspect; **✕** next to it clears the choice. Changes go into the table's own `.ini` and `medias`
folder, backed up first. Close VPX first. **Undo last change**, next to the picker, takes back the last save, whichever
section made it, and **Launch** starts the table.

- **Media**: a row per type (Playfield, Backglass, FullDMD, Wheel, Topper, the sounds, Loading, info and help, and
  Popper's own DMD, GameSelect, Other1 and Other2), with the monitor it is on, the **VPX 10.9** file (`medias`, and the
  `.directb2s` as **B2S**), the **Popper** file (or **\<popper default\>**) and what draws it while **Playing**.
  **\<blank\>** marks what is missing. **Show priorities** adds each plugin's priority to the Playing column.
  Drop a file on a **VPX 10.9** or **Popper** cell to add it there as that row's type (next to any file already
  there). **Edit** opens a type (one at a time), with the **VPX 10.9** box on the left, the **Popper** box on the right and the
  copy between them:
  - click a file to see it: pictures, videos (muted, looping, with controls) and sounds play in the page; a file the
    browser cannot play (flv, avi and the like) is shown as a still frame made with ffmpeg
  - click a file to pick it (**Show** / **Hide** shows it or hides it); the big **→** and **←** arrows between the
    boxes copy the picked file to the other side **as** the type chosen under the arrow (it starts on the matching
    type). The line below says the name it gets: `medias\(Type) <table>.ext`, or `<Popper's name for the
    table>.ext` in Popper (a table Popper does not list cannot be saved there). Popper's own folders (DMD,
    GameSelect, Other1, Other2) have no 10.9 side, so they have no arrow toward it
  - drag a file onto a box, or **Browse…** (Windows' own dialog, starting in the table's `medias` folder, made if
    missing), to add it (next to a file already there, or replacing it); **also in Popper / also in 10.9** saves it on
    the other side too
  - when the name is taken, the file is **added to** what is there, as `<name> (2)` (then (3) ...): VPX, MediaLoop and Popper
    all take more than one file of a type. Choose **Replace Existing** instead to swap it; the old file is kept in the table's
    `vpxwiz-backup` folder. **Undo last change** takes either back, on either side
  - **Open folder** opens that side's folder in Explorer
- **Health**: the table's screen problems, with **Show** and **Fix**, each time you pick it. **Check health** runs it again.
  With no problems, the Health section is hidden and a **Healthy** chip shows next to the table's name.
- **Screen Layout & Swapper** (opens and closes, like MediaLoop and Last run): your monitors left to right, drawn to shape, with a label in the corner (**Swapped**,
  **Changed**, **Not saved**) when it differs from your defaults. Under each monitor, a drop-down with what it shows: FullDMD / Score View, backglass, topper or
  nothing. Picking what another monitor shows swaps the two. **Save for this table** writes the table's `.ini` and
  resizes the DMD position to the new screen; **Use screen defaults** puts the table back.
- **MediaLoop: what plays on each window**: for the Backglass, ScoreView and Topper windows (the monitor each is on is
  shown, so a swap is easy to follow):
  - **Allow MediaLoop on the … window**: untick to switch MediaLoop **off on that window** for this table (off writes `none`, so whatever else the
    table has shows there)
  - what plays: MediaLoop's default (`medias\(Backglass) *` and so on), every file matching a pattern such as
    `medias\(ScoreView)*`, or files you pick and put in order (from the table's `medias` folder, Popper's media for the
    game, or any path)
  - a **run time** for each file, in play order: seconds, **E** (a video to its end), **S** (stays until the table ends),
    **R4-10** (a random time), **L3** (a video 3 times), **O** before any of them (once, the first time round); empty is
    the default. A value MediaLoop would not read is marked red and not saved
  - **Shuffle**, **Fade** (a crossfade, in seconds) and **Fit** (stretch, or keep the shape)
  - **Show this instead of** the B2S backglass, the PuP pack or the table's own screen, when one of those would draw
    the window: it gives MediaLoop the higher priority there, for this table only. Without it MediaLoop only shows
    where nothing else does

  **Save for this table** writes these into the table's `.ini`.
- **Show PinUP Popper screens**: Popper's screens as dashed boxes inside your monitors. Those Popper keeps on while a
  table runs are marked, per table. Popper's setup is only read.
- **Last run** (closed at first): the monitor each window opened on the last time VPX ran the table, what MediaLoop reports, PuP files
  not found and plugin errors, from `vpinball.log`.
- **Refresh table info**, next to the table picker, reads the table's files again.

A monitor is listed once VPX has used it (on Windows, **Screen Defaults** under Setup also lists the others).

---

## 🧪 New Inspect and Files pages (trial)

The Overview is now two pages, **Inspect** and **Files**, first in the top bar. The earlier pages stay, marked
**(old)**, to compare with.

- **Inspect** has two views: **Compact** (one row per table, open one for its detail) and **Full** (every table's
  screens side by side, in the menu and while playing, each screen in its own colour, with no *Playing* under the
  playfield). **Show Popper's / VPX 10.9's menu too** works in both. Point at a file name in Full to see its picture.
- **Files** is the Media Map with a picture of every file, 10.9 and Popper, and all the Media Map's filters (front end,
  **Show both sides**, **Blank / Can be copied / Complete**, types with **All types**, **Main types** and **VPX
  types**, search, **Fix selected**). A picture is drawn once: the same content on both sides of a cell is one
  picture (**10.9 = Popper**), and one already drawn for another type of the table says **same as** it. Point at a
  picture to see it larger, here, on Inspect and in the Editor, where a file also says which other file it equals.
  Video pictures need ffmpeg.
- **Edit** is a pencil, left of the status dot on Inspect and Files.
- **Problem and Review are counted apart.** A screen that shows nothing (the wheel aside) is a **Problem**; any other
  media that is missing is a **Review**. The bar under the page buttons shows both counts and Files' (click one to
  filter), with a red, amber or green border. In Compact a **blank** chip is red and a **missing** chip amber: point at
  one to see what it counts, click it to open that table at the part it is about. **Recommended setup** (the ⓘ
  button) is on Inspect and Files and in the Editor.
- **Drop a file on a cell** (Files, Inspect's grids and the Editor) to add it for that table and type, or **drag a
  picture to another cell of the same table** to copy it. Both ask first (type, VPX and/or Popper, **Replace**, and
  what the copy would be called) and **Undo last change** takes either back. Each can be switched off under **Setup**.
- **Per page** (25 to All) keeps a long list quick to draw. Both pages use the whole window.

---

## 🗂️ Media Map

Every table's media at a glance: one row per table, one column per type, for the front end you choose (**PinUP Popper**
or **VPX 10.9**, the same choice as on Inspect). It is checked by itself at start and the result is kept; **Check
again** runs it anew.

- **Cells**: **✓** the table has its own file for your front end, **copy** it has none but the other side does,
  **\<blank\>** neither side has one. Hover a cell for the file names. **Show both sides** adds what 10.9 and Popper
  each have.
- **Click a cell** (or **Edit**) to open the table in the Editor at that type; **← Media Map** brings you back.
- **Show**: **Blank**, **Can be copied** and **Complete**, with counts. **Type**: starts on Playfield, Backglass,
  ScoreView and Wheel; pick others, **All types** or **Main types**. **Search** by name.
- **Fix selected**: tick tables, then approve the list of copies into your front end for the types shown. Nothing is
  overwritten, and each table's **Undo last change** takes its copy back. A **\<blank\>** has no file on either side:
  add one in the Editor.

---

## 🎯 DMD Position

FullDMD videos and pictures are all different: each leaves its own dark box, in its own place and size, for the DMD. A
position carried over from 10.8's `DmdDevice.ini` is only right when the screen and the media match what you had then.
The app measures each table's own media instead.

**What is measured**, in this order:

1. The video or picture the table's PuP pack shows on the DMD screen (from `screens.pup`)
2. `medias\(ScoreView) *`
3. The backglass's own FullDMD art (`.directb2s`), when no PuP pack is on the DMD screen and there is no `.nix`

A table with more than one has a **Measure** choice. The app finds the largest dark rectangle of DMD shape and counts
how many sides a frame closes (4 is a clear box). When a logo or score digits cut the box, it finds the lit frame around
them instead.

**Use it**

1. **Scan New** measures new or changed tables, **Scan All** every table, **Show Scanned** shows earlier results.
   Scanning changes nothing.
2. Look at **Need a look** first. Clear boxes are ticked already.
3. Not right? **Click the picture.** Drag the red box, drag an edge, or draw a new one. Arrow keys move it, Ctrl +
   arrows resize it. **Center**, **Make it 4:1** and **Detect again** are there too.
4. **Apply ticked** (or **Apply** on a row), then **Launch**. In the large picture, **Apply & launch** does both.
5. **Undo ticked** takes the position out again.

**No DMD to adjust**, under a table's row, marks one whose backglass and FullDMD / DMD are built into its playfield
video or a screen VPX draws itself, with nothing to place. It is left out of every scan from then on (so there is
nothing to measure for it) and has its own filter pill.

In the pictures: **blue** is the 10.8 position, **purple** what VPX 10.9 uses now, **red** the new DMD, **green /
orange** the box found. With no box found, the large picture shows the 10.8 or 10.9 position instead, if one is known,
rather than a blank picture.

The position goes where the table reads it: `[Plugin.MediaLoop] ScoreView.DMD` in the table's `.ini`, a PuP pack's
`displays.pup`, or the backglass file. MediaLoop draws the DMD at that place; see [MediaLoop](#medialoop). Backglass art
needs VPX 10.9 build 7447 or newer.

**Download results (ZIP)** holds the pictures and the report. **Troubleshooting ZIP** holds only the tables you tick.

---

## ⚙️ Setup

- **Screen Defaults** (closed until you open it): what each monitor shows for every table that has no screens of its
  own. This writes `VPinballX.ini`, after a backup, and has its own **Undo**.
- **App config**: the Tables folder, `DmdDevice.ini`, the DMD screen, the PinUP Popper folder, ffmpeg and where ZIPs are saved. Also edges to
  add to every DMD.
- **Changes**: the last change to each table made in the Editor or on Inspect (media copies too), with **Undo**.
- **Updates**: **Check for app update** installs a newer version and restarts into it. To do that each time the app
  starts, tick the box here (it is off by default).

### MediaLoop

The [MediaLoop](https://github.com/Ltek/vpx-medialoop) plugin plays a table's media and draws the DMD at the position
set here. The top of the page shows whether it is installed, with **Install MediaLoop**, **Update MediaLoop** or **Set
up MediaLoop** when needed. Each asks first and keeps a copy of what it changes. Close VPX first.

---

## 🛡️ Safe by default

- Scanning and Health change nothing until you press Apply, Save or Fix.
- Every file is backed up first (table files into the table's `vpxwiz-backup` folder).
- A file that is a hardlink to your 10.8 install is replaced, never edited in place.
- Undo takes back only what the app wrote. Anything changed since stays.
- Close Visual Pinball X before applying: it writes its settings when it quits.
- Only clear boxes are ticked for you: a frame, or a dark box closed on at least 3 sides.

---

## 🧩 What you need

- Windows with **Visual Pinball X 10.9**, one folder per table
- **ffmpeg**. The app searches `tools\ffmpeg.exe` next to it, `PATH`, then your vPin folders (PinUP Popper installs a
  copy). If it finds none, put `ffmpeg.exe` in the `tools` folder or enter its path under Setup.
- **PinUP Popper** only if you want to compare and copy its media on the Media Map and in the Editor
- **MediaLoop**, for DMD positions on tables without a PuP pack or backglass art

---

## ⌨️ Command line

The DMD position can also be scanned and applied without the page. In PowerShell, type `.\run_screen_manager.bat`.

```
run_screen_manager.bat                              the page
run_screen_manager.bat --only "Cirqus"              dry run for folders with "Cirqus" in the name
run_screen_manager.bat --only "Cirqus" --apply
run_screen_manager.bat --new                        dry run for new or changed tables
run_screen_manager.bat --apply                      every table with a clear box
run_screen_manager.bat --undo
run_screen_manager.bat --list                       the table folders
run_screen_manager.bat --launch --only "Cirqus"     start that table in VPX 10.9
run_screen_manager.bat --check-update               (--update downloads; it installs at the next start)
```

`--tables` (default `C:\vPinball\VPinballX\Tables`), `--screen` (default `1280x720`), `--aspect 4`,
`--adjust T,R,B,L`, `--min-sides`, `--force`, `--ffmpeg` and `--vpx-root` change the defaults.

---

## 📝 Notes

- To troubleshoot, start `run_screen_manager_console.bat`: it shows what the app prints (otherwise in `vpxfitter.log`).
- Installed under the old name? `run_fitter.bat` and your shortcuts keep working.
- What changed in each version: [CHANGELOG.md](CHANGELOG.md).

---

## Credits

Made by [LTek](https://github.com/Ltek), MIT licensed. The `vpx109_*.py` modules come from the
[VPX Migration Wizard](https://github.com/Ltek/vpx-migration-wizard), which builds on
[sharkusk/vpx109-migrator](https://github.com/sharkusk/vpx109-migrator).
