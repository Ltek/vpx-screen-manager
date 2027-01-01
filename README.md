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
- 🧭 **Guide**: pick the front end you use (PinUP Popper or VPX 10.9's own), then go through its menu and then play, one table at a time, with the fix for each missing file (Popper's default media counts as missing)
- 📋 **Inspect first**: every table as Problem, Review or Healthy, filtered by kind (screens, MediaLoop, media), each row opening to its details, with **Ignore** for what you want as it is
- 🕹️ **PinUP Popper screens** drawn inside your monitors, with the ones Popper keeps on during play
- 👀 **What Shows Where & When**: what each screen shows in the PinUP Popper menu, in VPX's table selector and while the table runs, with blank and default screens marked
- 🎞️ **MediaLoop per table**: see which tables use VPX MediaLoop and which could, switch it on or off per window, pick the videos and pictures it plays on each window, give each one a run time (seconds, to its end, stay, random, loop, once), shuffle, crossfade, and show it instead of the table's B2S or PuP pack only where you say so
- 📜 **Last run**: which monitor each window really opened on and which files were missing, read from VPX's log
- 🗂️ **Media**: every table's media on both front ends in one grid (10.9's `medias` folder and the `.directb2s` backglass against PinUP Popper's POPMedia), green, amber or red, with one-press copy of everything one side lacks
- 🖼️ **Media Editor**: one table's files side by side with a preview of each picture, video or sound, and copy between 10.9 and Popper as any type, with **Replace** that keeps the old file and **Undo**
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
- [Guide](#-guide)
- [Editor](#%EF%B8%8F-editor)
- [Media](#%EF%B8%8F-media)
- [Media Editor](#%EF%B8%8F-media-editor)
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
      <a href="screenshots/all-tables.png"><img src="screenshots/all-tables.png" width="100%" alt="Inspect: every table as Problem, Review or Healthy, a row opened"></a><br><sub>Inspect: every table as Problem, Review or Healthy, one row opened (made-up tables)</sub>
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
      <a href="screenshots/guide-menu.png"><img src="screenshots/guide-menu.png" width="100%" alt="Guide: Popper's menu, one table at a time, with the fix for each gap"></a><br><sub>Guide: what Popper's menu lacks for one table, with the fix for each (made-up tables)</sub>
    </td>
    <td width="50%" valign="top">
      <a href="screenshots/guide-done.png"><img src="screenshots/guide-done.png" width="100%" alt="Guide: the summary, with the files still needed"></a><br><sub>Guide: the summary, and the files no side has yet</sub>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <a href="screenshots/media.png"><img src="screenshots/media.png" width="100%" alt="Media: every table's media on 10.9 and Popper"></a><br><sub>Media: each table's files on 10.9 and Popper, green, amber or red (made-up tables)</sub>
    </td>
    <td width="50%" valign="top">
      <a href="screenshots/media-editor.png"><img src="screenshots/media-editor.png" width="100%" alt="Media Editor: one table's files on both sides, with previews and copy"></a><br><sub>Media Editor: one table's files side by side, with previews and copy (made-up media)</sub>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <a href="screenshots/media-replace.png"><img src="screenshots/media-replace.png" width="100%" alt="Media Editor: a name that is taken offers Replace, and the old file is kept"></a><br><sub>Media Editor: when the name is taken, Replace keeps the old file and Undo puts it back</sub>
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

The app opens here: every table, with what needs fixing (**Problem**), what could be better (**Review**) and what is
fine (**Healthy**). The check runs by itself at start and its result is kept for the next start; **Check again** runs it
anew. After a change in the Editor, that table's row is checked again.

- **Show**: Problem, Review and Healthy, with counts; pick any of them together.
- **Kind**: Screens and layout, MediaLoop, Medias; pick one or more to see only those (MediaLoop + Review lists where
  MediaLoop could fill a screen).
- **Search** by table name.
- Each table is one row with its status and a short summary. Open it (**▸**) for the details:
  - each problem or review item, tagged with its kind (a problem also says Problem), with its buttons before the text: **Show** and **Fix** for the
    screen checks, **Copy to 10.9** or **Copy to Popper** for a type only one side has, and **Open in Media Editor** for the types neither has
  - **Ignore** on a review item you are happy with: it no longer counts, and the table can be Healthy.
    **Stop ignoring** takes it back
  - what shows on each screen in VPX's menu and while playing, as in the Editor
- **Edit** opens the table in the Editor; the **Inspect** tab brings you back, with the same filters and open rows.
- **Fix all shown** fixes every screen problem in the rows shown (each file backed up first; Undo is under Setup).

**Problem** means something does not work as set: a screen check below, or MediaLoop set for a window where it will
not show (a file not found, a run time it would not read, the B2S backglass, a PuP pack or the table's own screen
drawing the window, MediaLoop switched off). **Review** means it works, but a window is blank or shows only the plain
DMD where MediaLoop could play something the table or Popper has, or a media type (playfield, backglass, FullDMD, wheel, topper, sounds, loading, info, help) exists on only one of 10.9 and Popper, or on neither.
A window the table's B2S backglass, PuP pack or own screen draws is not suggested, nor a monitor you do not have.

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

## 🧭 Guide

Gets one front end right, one step at a time. You choose the front end you start your tables from, and the guide
checks only what that one shows.

1. **Front end**: PinUP Popper, or VPX 10.9's own front end. It is remembered; afterwards, **Now do** switches to the
   other one.
2. **Menu**, choosing and loading a table:
   - **Popper**: each screen its menu shows (the screens switched on in Popper's Global Settings and its menu theme).
     A screen is missing when the table has no file of its own there. When Popper shows its **default media** instead,
     that counts as missing too. Tables Popper does not list are left out.
   - **10.9**: the files VPX's table selector shows from each table's `medias` folder (playfield preview, backglass,
     FullDMD, topper when you have one, wheel, loading).
3. **Playing**, the same for both front ends: every monitor should be drawn by VPX (the table's B2S backglass, a PuP
   pack, its own screen, or MediaLoop). A window nothing draws, or that shows only the plain DMD, is missing. For
   Popper, a table where Popper keeps its own screens on during play is pointed out: turn that off in Popper.
4. **Done**: what is left per step, and the list of files that no side has yet (**Copy this list**).

Steps 2 and 3 go one table at a time, with **Back**, **Skip**, **Next** and a list to jump to any table. Each gap
has its fix: **Copy to Popper** or **Copy to 10.9** when the other side has the file (a backglass that is only a
`.directb2s` is copied out as its picture), **Open in Media Editor** when no side has one, or **Open in Editor** /
**Set up MediaLoop** when MediaLoop has the file but does not play it. **Copy everything that can be copied** does all
the copies of a step in one go, after a confirm. **Ignore** takes a gap out of the count. Nothing is overwritten, and
each table's **Undo last change** takes a copy back.

**Recommended:** let VPX draw every monitor while a table plays, and do not keep Popper's own screens on during play.
VPX then owns each screen, MediaLoop lets you choose the files per table, and nothing sits over a VPX window.

---

## 🖥️ Editor

Everything about one table, and where it is changed. The picker at the top starts empty (**Select Table**); pick a table
there, or use **Edit** on Inspect; **✕** next to it clears the choice. Changes go into the table's own `.ini` and `medias`
folder, backed up first. Close VPX first. **Undo last change**, next to the picker, takes back the last save, whichever
section made it, and **Launch** starts the table.

- **Health**: the table's screen problems, with **Show** and **Fix**, each time you pick it. **Check health** runs it again.
  With no problems, the Health section is hidden and a **Healthy** chip shows next to the table's name.
- **Screen Layout & Swapper**: your monitors left to right, drawn to shape, with a label in the corner (**Swapped**,
  **Changed**, **Not saved**) when it differs from your defaults. Under each monitor, a drop-down with what it shows: FullDMD / Score View, backglass, topper or
  nothing. Picking what another monitor shows swaps the two. **Save for this table** writes the table's `.ini` and
  resizes the DMD position to the new screen; **Use screen defaults** puts the table back.
- **MediaLoop: what plays on each window**: for the Backglass, ScoreView and Topper windows (the monitor each is on is
  shown, so a swap is easy to follow):
  - a tick to switch MediaLoop **on or off on that window** for this table (off writes `none`, so whatever else the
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
- **Media**: a button that opens this table in the [Media Editor](#%EF%B8%8F-media-editor).
- **What Shows Where & When**: what each monitor shows in three cases, with the file names.
  - **PinUP Popper menu**: the table's file in `POPMedia`, for each Popper screen that is switched on. A table without
    one shows Popper's default media, marked **Default**. A screen Popper's menu theme switches off is left out.
  - **VPX table selector**, VPX's own wheel when you don't use Popper: the table's `medias` files. A missing file leaves
    the screen **Blank**. A theme chosen there can change this.
  - **Table running**: what draws each screen, and the Popper screens kept on during play. Hover one for the window
    size. **Show priorities** adds which plugin priority wins and what it beats.
- **Show PinUP Popper screens**: Popper's screens as dashed boxes inside your monitors. Those Popper keeps on while a
  table runs are marked, per table. Popper's setup is only read.
- **Last run**: the monitor each window opened on the last time VPX ran the table, what MediaLoop reports, PuP files
  not found and plugin errors, from `vpinball.log`.
- **Refresh table info**, next to the table picker, reads the table's files again.

A monitor is listed once VPX has used it (on Windows, **Screen Defaults** under Setup also lists the others).

---

## 🗂️ Media

Each table's media on both front ends, in one grid. It is checked by itself at start (file names only, so it is quick) and
the result is kept for the next start; **Check again** runs it anew.

- **Columns**: the types VPX 10.9 reads from a table's `medias` folder, each paired with the PinUP Popper folder that
  holds the same thing: Playfield, Backglass (`BackGlass`), ScoreView (FullDMD, in Popper's `Menu`), Wheel, Topper,
  Audio, AudioLaunch, Loading, GameInfo and GameHelp. DMD, GameSelect, Other1 and Other2 exist only in Popper, and
  System gets a column when a file there is named after a table.
- **Cells**: the first mark is 10.9 and the second is Popper. **●** has a file, **○** has none. A table's
  `.directb2s` counts as a 10.9 backglass and shows **B2S**. **Green**: both sides have one. **Amber**: one side only.
  **Red**: neither. Hover a cell for the file names.
- **Filters**: **Missing on both sides**, **One side only** and **Complete**, with counts, and the types to show;
  search by name.
- **To Popper** and **To 10.9** copy every one-sided type in the rows and columns shown, by the pairs above. A confirm
  lists how many of each first. Nothing is overwritten, a table Popper does not list is skipped, and a backglass that
  is only a `.directb2s` is copied out as its picture.
- **Edit** opens the table in the Media Editor; **← Media** brings you back with the filters and scroll as they were.

---

## 🖼️ Media Editor

One table's media, a block for each type with **VPX 10.9** on the left and **Popper** on the right. The table picker is
shared with the Editor: a table picked in one is the table in the other. **Undo last change**, **Launch** and
**Refresh table info** sit next to it.

- **Preview**: click a file to see it. Pictures, videos (muted, looping, with controls) and sounds play in the page. A
  file the browser cannot play (flv, avi and the like, or a video codec it lacks) is shown as a still frame made with
  ffmpeg. The `.directb2s` backglass picture is listed on the 10.9 side.
- **Copy**: copies the file selected on the other side into this one, **as** any type (it starts on the matching type;
  for a Popper-only folder such as DMD you choose). The line below says the name the file will get:
  `medias\(Type) <table>.ext` on the 10.9 side, and `<Popper's name for the table>.ext` in Popper, read from
  Popper's database (a table Popper does not list cannot be copied into).
- **Replace** appears only when that name is already taken. The old file is kept in the table's `vpxwiz-backup` folder
  first, and **Undo last change** puts it back, on either side.
- **Open folder** opens that side's folder in Explorer.

Popper's database is only read. Files are written through a temporary name, so a copy that is interrupted leaves no
half file.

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
- **PinUP Popper** only if you want to compare and copy its media on the Media tab and in the Media Editor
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
