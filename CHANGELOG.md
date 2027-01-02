# Changelog

## v2027.01.02.90

- **Checking tables** counts from the start: it showed **0 of ?** while it did the screen checks, which are most of its
  work, and only counted the quick part after. It now counts both, once from 1 to the number of tables, and **Cancel**
  stops it during the screen checks too. A check that has not counted yet says **starting**.

## v2027.01.02.89

- **The tables are checked less often.** The checks (tables, media, files) run once each time the app starts, in the
  background, with the last result shown meanwhile; opening the page again does not start them again. After **Fix
  selected**, only the tables it changed are checked again (one at a time, in the status bar), not every table.
- **Cancel** in the status bar stops the checks after the table they are on; the last complete result stays, and a
  cancelled check does not start again by itself.

## v2027.01.02.88

- **Fix selected** is split into **Fix VPX**, **Fix Popper** and **Screens and settings**, each with its count and
  **Select all** / **Select none**; a line no longer repeats what its section says, and copies for the other front end
  are marked *optional* (unticked, as before). Its checkboxes sit beside their lines again.
- **Inspect**: an opened row has **Fix this table** (the same list, for that table) where the heading was.
- **Editor, Media**: each type's row has its screen's colour (as on Inspect), the VPX, Popper and Playing columns have
  their own, and the opened VPX and Popper boxes take their column's colour.
- The status bar is filled in when the app starts on another page than Inspect or Files.

## v2027.01.02.87

- **The old Inspect, Media Map and Overview pages are gone**: Inspect and Files replace them. A page you had open
  opens as its new one.
- **Status bar, Files**: counts the empty file slots (each table's type with no file for your front end, in the types
  shown on Files), adding **N can be auto-fixed** only when a copy from the other side would fill some. Clicking it opens
  Files on those cells.
- **What shows where and when** is easier to read: each screen has its own colour (as in Full), the monitor's name is in
  small letters beside the role (**FullDMD** (HETECH)), the menu and Playing rows have their own colour, and the text is
  brighter. Its **Fix** and **Ignore** buttons work on the new Inspect.
- README: Inspect and Files sections and new screenshots for them.

## v2027.01.02.86

- **A blank screen is a Problem, other missing media a Review**, counted separately: Inspect's Problem / Review /
  Healthy, the Compact chips (**blank** red, **missing** amber) and the new bar under the page buttons, which also shows
  Files' counts (click one to filter) and has a red, amber or green border.
- Compact: a **magnifier** opens a table's details (blue while open). Point at a chip to see what it counts; click it to
  open the table at that part, which flashes.
- **Recommended setup** note on Inspect (open at first) and Files (an ⓘ button), and in the Editor.

## v2027.01.02.85

- **Drop a file from File Explorer onto a cell** on Files, in Inspect's grids (Compact's detail and Full) and in the
  Editor, and **drag a picture from one cell to another cell of the same table** to copy it. Every drop asks first:
  the type (when the screen has more than one), VPX and/or Popper, **Replace**, and for a copy the name it would get.
  Nothing is overwritten; **Undo last change** takes it back. Under **Setup** each of the two can be switched off.
  The Editor's drops on its cells ask now too.
- **Files**: the **VPX = Popper** caption and the **same as** note no longer wrap and clip; grid captions say **VPX**
  instead of 10.9.

## v2027.01.02.84

- **The same picture is drawn once.** The app compares the files' content (read only when two have the same size), so
  on **Files** the same picture on both sides of a cell is one picture (**10.9 = Popper**), and one already drawn for
  another type of the table is a note (**same as Backglass**). In the **Editor** a file says which other file it equals.
- **Pictures on hover** on Inspect (Compact's detail grid too) and in the Editor, as on Files.
- **Edit is a pencil** everywhere, and on Inspect and Files it sits left of the status dot.

## v2027.01.02.83

- **The Overview is now two new pages, Inspect and Files.** The earlier Inspect, Media Map and Overview stay, marked
  **(old)**, at the end of the top bar.
  - **Inspect**: **Compact** (the rows) and **Full** (every screen side by side) views. In Full each screen has its
    own colour, the playfield has no *Playing* column, the *Table* heading is gone, each table link is its own
    address, and pointing at a file shows its picture. **Show Popper's / VPX 10.9's menu too** works in both views.
  - **Files**: the Media Map's filters (front end, **Show both sides**, **Show**, types with a new **VPX types**
    button, search, **Fix selected**) over pictures of the files. A file used for several types is shown once.
  - Both: **Per page**, the whole window's width, larger coloured **View** and **Recommend fixes for** buttons.

## v2027.01.01.82

- **Overview tab (trial)**: Inspect, Blank screens and the Media Map on one page; the separate pages are unchanged.
  - Views: **Inspect**, **Screens** and **Files**, sharing the front end, search, status filter, ticks and **Fix
    selected**.
  - **Files** shows every table and type with thumbnails of the 10.9 and Popper files side by side (**✓** / **✗**), a
    larger picture on hover, **Large thumbnails**, and a click through to the Editor. Video thumbnails need ffmpeg.
  - **Fix selected** there also offers, unticked, copies into the other front end.

## v2027.01.01.81

- **Media is now the Media Map**, worded like Inspect and the Editor:
  - choose the front end (shared with Inspect); each cell is **✓** (has its own file), **copy** (only the other side
    has one) or **\<blank\>** (neither), with **Show both sides** for the detail;
  - click a cell or **Edit** to open the table in the Editor at that type (**← Media Map** goes back);
  - **Show**: Blank / Can be copied / Complete; **Type** starts on Playfield, Backglass, ScoreView and Wheel;
  - **Select all / none** and **Fix selected**, with the list to approve, replace **To Popper** / **To 10.9**.
- **Status bar** under the page buttons shows what is running (checks, Fix selected, app update, MediaLoop install)
  with a progress bar, and hides when nothing is.

## v2027.01.01.80

- **The checks running in the background** (tables, media, the Media tab) show in the bar at the top, where an update
  shows too.
- **Inspect**: one row opens at a time, and the **Next** buttons are gone.
- **Editor, Media**: drop a file straight onto a **VPX 10.9** or **Popper** cell to add it there as that row's type
  (next to any file already there; Undo takes it back). The choice when a name is taken reads **Add to** /
  **Replace Existing**.

## v2027.01.01.79

- **Media can be added, not only replaced.** When a copy or a new file would get a name that is taken, it is added
  beside it as `<name> (2)` (then (3) ...), since VPX, MediaLoop and Popper all take more than one file of a type.
  **Replace it** is the other choice, and keeps the old file. Undo takes either back.
- **Editor, Media**: the copy between the boxes is a big **→** / **←** arrow with the type under it (**Choose a type**
  only in the list) and, when the name is taken, **Add beside it** or **Replace it**. A direction with nothing to copy
  is not shown, and Popper's own folders (DMD, GameSelect, Other1, Other2) have no arrow toward 10.9. Each file has
  **Show** / **Hide**, and clicking a shown file hides it.
- **Inspect**: the column chips look like the ones in the opened row (colored text and border on a dark background),
  and the MediaLoop column is **MediaLoop settings**.

## v2027.01.01.78

- **Inspect only shows; the Editor fixes.**
  - Status is a colored dot (red a problem, yellow something missing, green fine), and the What column is now one
    column each for **Screens / Layout**, **MediaLoop**, your front end's **menu** and **Playing**, with red
    "problem" and yellow "missing" chips.
  - The What Shows Where & When grid has no fix or copy buttons, and **Next table to fix** is now **Next**.
  - **Blank screens**: clicking a blank entry opens the table in the Editor at that type.
  - **Fix selected**: tick tables (**Select all shown** / **Select none**), then **Fix selected** lists every fix the
    app can make for them (screen fixes, copies from the side that has a file, MediaLoop put first where it has the
    file, switching MediaLoop on). Untick what you do not want, then **Fix these**. It replaces **Fix all shown** and
    **Copy everything that can be copied**.
- **The Editor and the Media Editor are one page.** The Media Editor tab is gone.
  - The Editor's **Media** grid replaces What Shows Where & When and the Media card: a row per type with its monitor,
    the 10.9 file, the Popper file (or \<popper default\>), and what draws it while **Playing**; **Show priorities**
    adds each plugin's priority. The "one side only" chips are gone.
  - **Edit** opens a type with the 10.9 box on the left, the Popper box on the right, and **Copy →** / **← Copy**
    (each with its **as** type and **Replace**) between them. Each box takes a dropped file or **Browse…**, with
    **also in Popper / also in 10.9**.
  - **Screen Layout & Swapper**, **MediaLoop** and **Last run** open and close (remembered); Last run starts closed.
  - **← Inspect** / **← Media** goes back when you came from there.
- **MediaLoop in the Editor**: the window tick reads **Allow MediaLoop on the … window**, since ticked only means it
  is not switched off there; the line under it says whether it plays.

## v2027.01.01.77

- **Inspect, Blank screens** (one click): only the tables with a screen that shows nothing, one row each, with a
  **Menu** (your front end's) and a **Playing** column for every monitor. Each entry says what the screen shows, or
  **\<blank\>**, **\<popper default\>** (Popper's stand-in counts as blank) or **\<live DMD only\>**; a table Popper
  does not list says so instead of its Popper menu.
- Click a blank entry to fix it right there: **Copy to Popper** / **Copy to 10.9** when the other side has the file,
  or drag a file onto the box, or **Browse…** (Windows' own dialog, starting in the table's `medias` folder, made if
  missing), with a preview before **Save**. Playing media is saved in `medias` (MediaLoop plays it); menu media in
  both Popper and `medias`. Nothing is overwritten unless **Replace** is ticked (the old file is kept), and Undo takes it
  back.
- A Popper screen kept on during play is named in the Playing column, with the advice to turn it off in Popper.

## v2027.01.01.76

- **Inspect and the Guide are one page.** The Guide tab is gone; its steps live in Inspect:
  - At the top, choose the front end you fix the media for, **PinUP Popper** or **VPX 10.9's own front end**
    (remembered), with the recommendation to let VPX draw every monitor during play.
  - An opened row's **What shows where and when** grid shows your front end's menu and **Playing**. Each gap sits in
    its cell as **Missing** or **Default media**, with its fix there: **Copy to Popper**, **Copy to 10.9**, **Edit
    media** (the Media Editor, opened at that type), **Open in Editor** or **Set up MediaLoop**, and **Ignore**. Gaps
    with no screen of their own (such as Popper's Loading video) are listed under the grid.
  - **Show … too** adds the other front end's menu row.
  - **Next table to fix** closes the row and opens the next one that needs something.
  - **Copy everything that can be copied** does every copy in the rows shown.
  - The Kind filter has your front end's menu media and Playing media; a table with gaps is **Review**. The separate
    Medias lines and MediaLoop's "could play" suggestions are replaced by the grid.
- **Media Editor**: a row per type with what 10.9 and Popper have, and **Edit** to open one row with its previews and
  copy (one row at a time). **← Inspect** returns when you came from there.

## v2027.01.01.75

- **Guide tab**: fixes one front end at a time. Pick **PinUP Popper** or **VPX 10.9's own front end**, then go through
  two steps, one table at a time (**Back**, **Skip**, **Next**, or jump to a table):
  - **Menu**: for Popper, each screen its menu shows (as Popper's Global Settings and menu theme set them); a screen
    showing Popper's default media counts as missing. For 10.9, the `medias` files its table selector shows.
  - **Playing**: every monitor drawn by VPX (B2S, PuP pack, the table's own screen or MediaLoop); a window nothing
    draws, or that shows only the plain DMD, is missing. A table where Popper keeps its own screens on during play is
    pointed out, with the advice to turn that off in Popper.
  - Each gap has its fix: **Copy to Popper** / **Copy to 10.9**, **Open in Media Editor** when no side has a file,
    **Open in Editor** or **Set up MediaLoop** when MediaLoop has the file but does not play it. **Copy everything
    that can be copied** does a step's copies in one go. **Ignore** takes a gap out of the count.
  - **Done** lists what is left and the files no side has yet (**Copy this list**), and **Now do** switches to the
    other front end.
- The Media Editor's back button returns to the Guide when you came from it.

## v2027.01.01.74

- **Editor**: the Medias Checker card is replaced by a short **Media** card with **Open in Media Editor** for the chosen
  table (the Media tab and the Media Editor do all of it, for one table or every table).
- **README**: new Media and Media Editor sections, and new screenshots of both (made-up tables and media); the Inspect
  and Editor screenshots are retaken.

## v2027.01.01.73

- **Media tab, bulk copy**: **To Popper** and **To 10.9** copy every one-sided type in the rows and columns shown (the
  default pairs; Popper's Menu is the ScoreView). A confirm lists how many of each type first. Nothing is overwritten,
  a table Popper does not list is skipped, and a Backglass that is only a `.directb2s` is copied out as its picture.
  Each table's **Undo last change** takes its copy back.
- **Inspect, Medias**: every media type is compared between 10.9 and Popper, one line per type that only one side has
  (**Copy to 10.9** or **Copy to Popper**, each with **Ignore**), and one line for the types neither side has
  (**Open in Media Editor**; ignoring it hides it until the set of missing types changes). A table Popper's database
  does not list only gets the lines about what Popper has. **Copy to Medias** is now **Copy to 10.9**.

## v2027.01.01.72

- **Media Editor tab**: one table's media, a block for each type with two panels side by side, **VPX 10.9** (its
  `medias` files, and the `.directb2s` backglass picture) and **Popper** (its POPMedia files for the table).
  - Click a file to see it: pictures, videos (muted, looping, with controls) and sounds play in the page. A file the
    browser cannot play (for example flv) is shown as a still frame made with ffmpeg.
  - **Copy** puts the file selected on one side into the other, as any type (the **as** list defaults to the matching
    type; a Popper-only folder such as DMD asks you to choose). The line under it says the name the file will get.
    Nothing is overwritten: when the name is taken, **Replace** appears, and the old file is kept first.
  - Popper's files are named after the table's name in Popper's database; a table Popper does not list cannot be copied
    into, and the panel says so.
  - **Undo last change** (beside the table picker) takes a copy back on either side, a replaced file included.
  - **Open folder** opens that side's folder in Explorer (Windows).
  - The picker is shared with the Editor: a table picked in one is the table in the other. **Edit** on a Media row
    opens this tab, and **\u2190 Media** brings back the Media tab with its filters and scroll as they were.

## v2027.01.01.71

- **Media preview, groundwork**: the app can now show a table's media file in the page. Only a picture, video or sound
  file under the Tables folder, Popper's media folders or the app's own picture folders is served (the path is checked,
  `..` and links that lead elsewhere are refused, and the page's token is required). A video can seek, and a video the
  browser cannot play (for example flv or avi) can be shown as a still frame, which needs ffmpeg. Nothing on the page
  changes yet.

## v2027.01.01.70

- **Media tab**: one row per table, one cell per media type, showing what each front end has. In a cell the first mark
  is 10.9 (its `medias` folder, or the table's `.directb2s` as **B2S** for the Backglass) and the second is Popper:
  filled has a file, hollow has none. The cell is green when both sides have a file, amber when only one does and red
  when neither does. DMD, GameSelect, Other1, Other2 (and System, when a file there is named after the table) exist
  only in Popper. Filter by status (**Missing on both sides**, **One side only**, **Complete**, with counts) and by
  type, and search by name. The scan reads file names only, runs in the background and is kept between runs
  (`media-status.json`). **Edit** opens the table in the Editor.

## v2027.01.01.69

- **Media model (groundwork for the Media Checker)**: the app can now list one table's media on both sides, column by
  column: every 10.9 `(Type)` file against its Popper folder, the Popper-only folders (DMD, GameSelect, Other1,
  Other2, and System when a file there is named after the table), and the table's `.directb2s` as a Backglass.
  Popper's FullDMD screen is read from its **Menu** folder. The B2S backglass picture can be taken out as a file.
  Copying one file between the sides (any type to any type) keeps the old file when it replaces one, and the table's
  **Undo last change** takes a copy back on either side. Nothing on the page changes yet.

## v2027.01.01.68

- **Editor**: when the health check finds nothing, a **Healthy** chip shows next to the table's name and the Health
  section is hidden. It comes back when there is something to fix.

## v2027.01.01.67

- **Inspect items**: only a problem carries a status chip. A review item shows just its kind, since its row already
  says Review. The MediaLoop suggestion no longer says "or copy it into medias" (the Medias item has **Copy to
  Medias**).
- **The saved check is redone after an update**: a check saved by another version is not shown, so item text from an
  older build (such as "(Copy brings it over)") no longer stays until **Check again**.

## v2027.01.01.66

- **Tabs renamed**: All Tables is **Inspect** and Table is **Editor**.
- **Inspect items**: each says its kind in a colored chip (Screens, MediaLoop, Medias), with its buttons before the
  text. **Copy** is **Copy to Medias** and **Mark as fine** is **Ignore** (**Stop ignoring** takes it back). The text
  no longer repeats the kind ("medias has no…", "MediaLoop is set…").
- **Editor**: **Undo last change** and **Launch** sit next to the table picker, and **✕** there clears the choice.
  The separate heading card with **← All Tables** is gone; the Inspect tab goes back.

## v2027.01.01.65

- **All Tables is the first tab**: every table in one grid as **Problem**, **Review** or **Healthy**, from its screens
  and layout (the Health checks), MediaLoop and its media. Filters by status and by kind combine, with counts; search by
  name. A row opens to its details: each item, with **Show** and **Fix** for the screen checks and **Copy** for media
  Popper has, and what shows on each screen. **Mark as fine** takes a review item you are happy with out of the count.
  **Edit** opens the table in Table, and **← All Tables** there comes back with the same filters and open rows. **Fix
  all shown** fixes the screen problems in the rows shown. The check runs at start and is kept for the next start;
  a table's row is checked again after a change to it.
- **Table** holds everything about one table: its health, the Screen Layout & Swapper, What Shows Where & When, the
  Medias Checker, MediaLoop's settings and Last run, with one **Undo last change** and **Launch**. Its picker starts
  empty (**Select Table**).
- The Health tab and the Screens/Editor split are gone: their parts are in All Tables and Table.

## v2027.01.01.64

- **Screens and the new Editor.** Screens only shows what a table does (the layout, What Shows Where & When, Last run,
  and which tables use MediaLoop); the new **Editor** tab holds everything that changes the chosen table: the Screen
  Swapper, MediaLoop's settings and the Medias Checker, with one **Undo last change** and **Launch** at the top. The
  table picker is on both, and **Edit this table** goes from Screens to the Editor. **Screen Defaults**, which change
  every table, are under Setup now.
- **MediaLoop: which tables use it**, on Screens: **Check all tables** lists the tables and windows where MediaLoop
  plays (its default, or the table's own choice), and the windows where it could fill a screen that is blank now or
  shows only the plain DMD, from the table's `medias` or Popper's media. A window the table's B2S, PuP pack or own
  screen draws, or a monitor you do not have, is not suggested. **Edit** opens the table in the Editor at its MediaLoop
  settings.
- **MediaLoop on or off per window**: a tick in each window's heading (off writes `<Window> = none` for that table).
  A window with nothing in `medias` but something in Popper says so, and how to use it.
- Undo after a MediaLoop save was greyed out until the table was picked again.

## v2027.01.01.63

- **MediaLoop: what plays on each window**, a new card on Screens for the chosen table. For each window (Backglass,
  ScoreView, Topper, with the monitor it is on): MediaLoop's default, a pattern (`medias\(ScoreView)*`), files you
  pick and order (the table's `medias`, Popper's media for the game, or a path), or nothing; a run time per file
  (seconds, E, S, R4-10, L3, O, as VPX MediaLoop 2027.01.01.10 reads them; a value it would not read is refused);
  Shuffle, Fade and Fit. **Show this instead of** the B2S backglass, PuP pack or the table's own screen raises
  MediaLoop's priority on that window for that table only (one above what would win). Saved in the table's `.ini`
  with a backup, and **Undo last change** takes it back.

## v2027.01.01.62

- **A table's own DMD screen comes first, over a PuP pack.** On a table with its own ScoreView `.nix` (a VPMU game's
  LCD), Health no longer offers to put the PuP pack first on the DMD screen. It finds a PuP pack or the B2S drawing
  there instead of the table's own screen, and **Fix** gives Nixie the highest priority for that table
  (`Priority.Nixie = 50` or more; it can be undone). Batman 66 SLE's screen was squeezed into the DMD slot of its
  PuP pack, made for the older table's 128x32 DMD, because the migration had set `Priority.PUP = 40` for it. The
  backglass and topper are left to the pack.

## v2027.01.01.61

- **Health no longer flags `Style: Auto` or `Style: Colorized` on a DMD in a `.nix`** ("VPX drops the whole file").
  VPX 10.9 reads both since build 7447 (commit ed18c2d4d, 2026-12-19); Wasteland Clowns' `.nix` loads fine. A Screen
  still takes only `LCD` or `CRT`. (The wizard's `.nix` check, shared with this app, from VPX Migration Wizard
  2027.01.01.109.)

## v2027.01.01.60

- **A table that shows its own ScoreView screen gets no DMD position.** A table whose `.nix` (named like the table)
  has a ScoreView layout, as a VPMU game's LCD does, is not measured and nothing is placed for it: the note says it
  shows its own screen. VPX MediaLoop 2027.01.01.9 leaves that window to the `.nix`. Batman 66 SLE had a DMD box
  fitted to its FullDMD video, which drew its 16:9 screen small over the video.
- **Health finds a position placed before**: such a table with a `ScoreView.DMD` line already in its `.ini` is
  listed, and **Fix** takes the line out (it can be undone).

## v2026.12.30.59

- No more console windows flashing while scanning: the measuring tool now runs with no window on Windows.
- **No DMD to adjust**: mark a table whose backglass and FullDMD / DMD are built into its playfield video or a screen
  VPX draws itself. It is skipped while scanning (nothing measured, so no console flash for it either) and has its
  own filter pill on DMD Position.
- The large picture no longer shows blank for a table with no box found: it shows the 10.8 or 10.9 position instead,
  if one is known.

## v2026.12.29.58

- The **What you see** card is now **What Shows Where & When**.
- **Show priorities** on that card: which plugin priority wins each screen while the table runs, and what it beats.

## v2026.12.29.57

- Under each layout box there is now only the drop-down (and **Saved now** while you have an unsaved change). What
  draws a screen is in **What you see**; hover a **Playing** cell for the window size and what else has something there.
- File names in **What you see** are white, and **Wheel** is a dark label.

## v2026.12.29.56

- **What you see** shows the file names again, and the file or pack behind each screen while the table runs.
- The `medias` and Popper file names under the layout boxes are gone, now that the card below lists them.

## v2026.12.29.55

- **What you see** is shorter: each column is named for what the screen is for, files show as **Video** or **Image**
  (hover for the name), and a chip names anything that is not the column's usual.
- The wheel is listed in both menu rows, and a table without a wheel image says so.

## v2026.12.29.54

- **What you see** follows Popper's menu theme: a screen the theme switches off is left out, and one it places on
  another screen is listed there.

## v2026.12.29.53

- **What you see**, a new card under the layout: what each screen shows for the chosen table in the PinUP Popper menu,
  in VPX's own table selector, and while the table runs. It marks a screen that is **Blank** or shows Popper's
  **Default** media.

## v2026.12.28.52

- One legend for the PinUP Popper screens, above the layout, with its own color for each box.
- No **Default** label on a screen that is unchanged.

## v2026.12.28.51

- Each screen on the layout has a label in its corner for the chosen table: **Default**, **Swapped**, **Changed** or
  **Not saved**.

## v2026.12.28.50

- The health check runs by itself each time you pick a table.
- It finds a VPMU game whose `.nix` is made for another screen size (so no DMD shows), or that needs one and has none.
  **Fix** writes it, keeping the old one, with Undo.

## v2026.12.28.49

- **Last run**: what VPX did the last time it ran the chosen table: the monitor each window opened on, what MediaLoop
  reports, PuP files not found and plugin errors.
- **Drawn by** under each screen: the plugin expected to draw it, and what it beats.
- **PinUP Popper**: **Show PinUP Popper screens** draws them inside your monitors; the screens Popper keeps on during
  play are listed per table.
- **Health** warns when Popper starts VPX with other settings than the app edits, or keeps a screen on over a VPX window.

## v2026.12.28.48

- **Check health** next to the table picker lists the chosen table's problems, with **Show** and **Fix**.
- Health finds a table whose `.ini` draws the backglass or FullDMD inside the playfield; **Fix** puts them back on your
  screens. The layout says so too, instead of "Nothing".

## v2026.12.27.47

- **Screens**: the layout and the swapper are one section, with each screen's choice and files under its picture.
- **Refresh table info** next to the table picker reads the table's files again.

## v2026.12.27.46

- **Health** counts pictures from screens a PuP pack stacks on the backglass, and offers the table's backglass video in
  `medias` when a PuP pack hides it and there is no B2S file.

## v2026.12.27.44

- **Health** no longer reports a PuP file as missing when the screen still has something to show (another file beside it,
  the FullDMD screen, or a B2S backglass that draws anyway).
- A PuP pack that takes the backglass with nothing to show, hiding the B2S, is explained and has a **Fix**.

## v2026.12.27.43

- A FullDMD that a table's `.ini` puts on the backglass or playfield screen is reported as **FullDMD on the wrong
  screen**. **Fix** puts it back on your FullDMD screen. Before, it was reported as a window too small, and **Fix**
  stretched it over the backglass.

## v2026.12.27.42

- **Screens**: choose the table first; each screen shows the file set for it in `medias` and in PinUP Popper.
- New **Medias Checker**: what a table's `medias` folder lacks, and **Copy** from Popper's media, for one table or all.
- **Screen Defaults** starts closed.
- **Setup** has the PinUP Popper folder (found by itself).

## v2026.12.27.41

- **Setup** explains what MediaLoop is and why it is installed, with its state and a link to its README.

## v2026.12.27.40

- **Normal screens** is now called **Screen Defaults**.

## v2026.12.27.39

- **Health** has a **Show** button: your screens with the problem one marked, and **Fix**, **Adjust the DMD** and
  **Launch**.
- The large popups scroll on a short window, so **Close** can no longer be cut off.

## v2026.12.27.38

- The selected tab's bottom border shows again, and the line under the header is gone.
- New README: every current feature, with screenshots.

## v2026.12.27.37

- The repository is now `Ltek/vpx-screen-manager`: updates and downloads use the new name.

## v2026.12.27.36

Ready for the rename to VPX Screen Manager. **Install this version before the repository is renamed**; an older copy
cannot update afterwards.

- The app's files are now `vpx_screen_manager.py`, `run_screen_manager.bat` and `run_screen_manager_console.bat`.
  An installed copy keeps working from `run_fitter.bat` and your shortcuts.
- Updates are looked for under the new repository name, then the old one.

## v2026.12.27.35

- Updating works as in VPMU Manager: **Check for app update** installs a newer version and restarts in one press.
- The app no longer goes online when it opens. Tick **Check for an app update when it starts** under Setup to have it do so.

## v2026.12.27.34

- **DMD Position** also measures a backglass's own FullDMD art (`.directb2s`), for tables with no PuP pack on the DMD
  screen and no `.nix`. Apply writes the DMD's place into the backglass file (backed up first) and puts B2S first for
  that table. Needs VPX 10.9 build 7447 or newer.
- **Health** flags backglass art that shows an empty DMD window.

## v2026.12.27.33

- **Screens** has **Normal screens**: choose what each monitor shows for every table, with Undo.
- **Health** also checks `.nix` layouts VPX will not load, and repairs the safe cases.

## v2026.12.27.32

- New **Health** tab: tables with 10.8 window settings, a DMD window too small, the wrong plugin drawing a screen, two
  plugins tied, or a PuP pack video missing. **Fix** (or **Fix all shown**) changes only the table's `.ini`.
- **Setup** lists the changes made to tables, each with **Undo**.

## v2026.12.27.31

- The app is now **VPX Screen Manager** (the download keeps its name, so updates still arrive).
- Tabs: **Screens**, **DMD Position**, **Setup**.
- **Screens** draws your screens left to right with what each shows, and for a table lists per screen what is saved now,
  what it normally shows, how the window sits, and what the table has for it.

## v2026.12.27.30

Fixes:

- **Apply** on a table without an `.ini` wrote nothing but reported it as applied. It now makes `<table>.ini`, and only what was written counts as applied.
- **Apply** could write to another `.ini` in the folder; it uses the table's own.
- **Undo** put the whole old file back, losing later changes (a screen swap, say). It now undoes only the DMD position.
- **Screen Swapper** failed on a table `.ini` from 10.8 that names a screen by number.
- **Apply** and **Undo** wait for Visual Pinball X to be closed.
- A table whose DMD window is smaller than its screen is flagged, with a button to make the window the whole screen.
- **Screen Swapper** has **Undo last change**, including for **Use my normal screens**.
- A hardlinked 10.8 `.ini` is no longer edited in place.

## v2026.12.27.29

- Filters, search boxes, colors, brightness, the Show boxes and open sections are kept between starts (they were lost every time).
- Values you change under App config, and the two ticks above Scan, are kept too. Empty a box to go back to what the app finds.

## v2026.12.27.28

- The header looks like VPMU Manager's: no background panel, the same title, version and buttons.

## v2026.12.27.27

- The per-row **Nudge this table** boxes are gone: click the picture, the large view adjusts the same values.
- **Launch** and **Apply** no longer break in the middle of the word in a narrow window.
- The position labels (10.8, 10.9 now, New) are larger and white.

## v2026.12.27.26

- **DMD Fitter** (the scan) is at the top and **Screen Swapper** below it.
- The positions are stacked in one column, named **10.8**, **10.9 now** and **New** (10.8's comes from `DmdDevice.ini`
  only, not from Popper). The table fits a narrower window.
- A click or a slip in the large picture no longer draws a tiny DMD box.
- Fixed: a table whose `.ini` gives the FullDMD a DMD-sized window on a named screen had its positions resized wrongly
  since 2026.12.27.24.

## v2026.12.27.25

- The folders and screen settings are in their own **App config** section, closed unless something was not found.
- The table list under **Swap screens for a table** has a text search; drop-downs look like VPMU Manager's.

## v2026.12.27.24

- **Swap screens for a table**: choose what each screen shows (FullDMD, backglass, topper or nothing), for one table.
  Only that table's `.ini` changes, the DMD position is resized to the new screen, and **Use my normal screens** undoes it.

## v2026.12.26.23

- **MediaLoop is looked after too.** The update check (when the page opens, and **Check for update**) also looks for a
  newer MediaLoop plugin, with a button to install or update it (the old copy is kept in `_previous`), and **Set up
  MediaLoop** when VPX is not set to use it. Without MediaLoop the fitted DMD positions are not used.

## v2026.12.26.22

- **The PuP pack's FullDMD media is measured.** When a table's PuP pack draws the DMD screen (its FullDMD screen, else its DMD screen, in `screens.pup`), that is what VPX 10.9 shows, so the fitter now measures the pack's own file (for example `TRON-NEON\PuPAlphas\TRON_FullDMD.png`) and not `medias\(ScoreView) *`. Before, a table like Tron Neon got a box measured on its Popper video, which VPX never shows. Tables without such a pack are measured as before. Those that have one are measured again by the next Scan New.
- **Measure:** a table with both a PuP pack and a `medias` video can choose which one is measured (Automatic, PuP pack, medias folder). A pack that shows several files on the DMD screen also gets a **File** choice. The choice is kept for the table and measures it again at once. The table shows which media was measured.
- **Show Scanned** next to Scan All: shows the tables measured before, as they were measured, without measuring anything, and how many are not measured yet.
- **Edited** / **Not edited** and a text box above the table list narrow it (by table name or media); the counts follow them, and Tick all shown ticks only what is shown.
- A table's row has **Apply** (just this table) next to **Launch**, instead of Apply & launch. The large picture keeps Apply & launch.

## v2026.12.24.21

- **Fixed: Deadpool's neon frame was missed.** A small framed shape inside the box (the logo) was found first and stopped the search before the white frame round it was looked for. The frame searches for a grey or bright inside now all run, and the largest frame wins. Deadpool: 56,408,1172,268 (was 240,328,820,332), with Automatic and with "a white frame round a bright inside". Because the measuring changed, the next Scan New measures every table once.
- **Check for update** at the top of the page looks on GitHub at once (before, only when the page was loaded); **Update & restart** shows up when there is a newer version.
- **Save ZIPs to a folder:** under Folders and options, **Save ZIPs to this folder** (for example `C:\vPinball`). When it is set, Download results and the troubleshooting ZIPs are written there and the page says where; empty, they go to your browser's Downloads as before. It is remembered (`dmd-fitter-settings.json` next to the app).

## v2026.12.24.20

- **Troubleshooting ZIP** for just the tables that need a look: **Troubleshooting ZIP (ticked)** under the table list, or **Troubleshooting ZIP** in a table's large picture. It holds, per table, the grey samples the box is measured on (darkest and brightest), the plain and the marked picture, its report row and its own settings, plus the app's version and options: a few hundred KB per table instead of the whole folder.
- **Make it 4:1** in the large picture: the new DMD becomes 4:1 (a 128 x 32 DMD), keeping its width and center.

## v2026.12.24.19

- **No command window**, like the VPX Migration Wizard: `run_fitter.bat` (no options) starts the app without a window, and the page in the browser is the app. **Stop** at the top of the page stops it (it also stops by itself a few minutes after the page is closed). What it prints goes to `vpxfitter.log` next to it; if the page cannot start, a message box says why.
- `run_fitter_console.bat` runs it in a window instead, to troubleshoot. Command-line options (`--apply`, `--update`, ...) run in the window as before.

## v2026.12.24.18

- **Flickering frames are found (Deadpool).** The box is measured on a few moments of the video. Dark insides are still found on the darkest of them (something moving through the box does not cut it), but frame lines are now found on the brightest: a neon frame that flickers was dark in one moment, so only the white letters inside it were left and taken as the frame. Because the measuring changed, the next Scan New measures every table once.
- The results ZIP's `sample\` now also holds `<table>.max.png`, the brightest picture the frame lines are found on.

## v2026.12.24.17

- **Scan New skips the tables you fixed.** A table this app applied, still at that position, and whose video or picture did not change since, is not measured again: it shows as Fixed straight away. Each Apply now also records the media's name, size and time in the table's `vpxwiz-backup\dmd-fitter.json`.
- **Older Apply records are migrated:** one made before this version (without the media) counts as unchanged when the table is still at the position the app wrote, and gets the media's details written into it, once.
- Scan New saves what it measured every 10 tables, so a scan that is stopped keeps its work.

## v2026.12.24.16

- **Choose the color of each box** in a table's large picture, next to its checkbox: the new DMD, 10.8 / Popper, VPX now, the dark box found and a frame found. Pick one that stands out (a red DMD box disappears on a red neon frame). The colors are remembered and used everywhere on the page.
- **Download results (ZIP)** now also holds `sample\`: the small grey picture each table is measured on, exactly, so a review can check the detection on what the app really sees.

## v2026.12.24.15

- **Chips in the table list:**
  - **✓ Applied <date>** (green): this app wrote the table's position, and it is still that one. These tables are under the **Fixed** filter and not ticked.
  - **Applied <date>, changed since** (yellow): this app wrote a position once, but it is different now (changed by hand, or by another tool).
  - **Edited** (blue): you nudged it, placed it by hand, chose a detection method or Use current setting.
- Where it comes from: every Apply is recorded in the table's `vpxwiz-backup\dmd-fitter.json`, so the chips are there in every later session too.

## v2026.12.24.14

- **Scan New and Scan All.** The app now remembers what each table's FullDMD media measured (`dmd-fitter-cache.json` next to the app, with the media's name, size and time). **Scan New** measures only tables that are new or whose video or picture changed; the others keep their measurement (no ffmpeg), while their current VPX and 10.8 / Popper positions are read again. **Scan All** measures every table again. A new version of the measuring makes Scan New measure everything once. Command line: `--new`.
- **Tables fixed earlier are known:** a table whose position is still the one this app last wrote (its `vpxwiz-backup` log) says "fixed earlier (applied by this app, <date>)", is not ticked, and is listed under **Fixed**.
- Tables whose measurement was kept show **unchanged**.

## v2026.12.24.13

- **Use current setting: VPX / Popper**, for each table (in the list and in the large picture): for a video without a frame, where the position you have now is right. VPX keeps its position as it is; Popper uses the 10.8 / Popper one. Drawing or dragging the box clears it.
- **Pictures in color** (a frame of the video), and a **Brighten** slider (1x to 10x, remembered) for dark videos where the box is hard to see. The box is still measured on the grey version.
- **Better detection:**
  - A thin white frame round a grey inside, with a dark strip above it (Defender).
  - A dim, rounded frame on a black picture, the black above it as dark as inside (Spiderman, Thundercats, The A-Team).
  - A frame that also takes in a lit part of the picture next to the dark box now gives way to the dark box (Daredevil).
  - On the same 168 media: 124 tables with a clear box (120 before); the known-good tables did not move.
- **Fixed: scanning a bright, busy picture could take minutes** (every row looked like a frame line at the lower brightness levels); each picture is now measured in about a second at most, and a test makes sure it stays so.

## v2026.12.24.12

- **Fixed: Update & restart hung on "Installing ... and starting again".** The restart now works the way the VPX Migration Wizard's does: a helper in its own (minimised) window waits for the app and for the window running `run_fitter.bat` to close, copies the new files in (the replaced ones go to `_previous\last`; if the copy fails, they are put back), and starts the app again on the same port; the page reloads by itself. Every step is written to `vpxfitter-update.log` in the app's folder. If the app is not back within 90 seconds, the page says so.

## v2026.12.24.11

- **Show or hide each box in the large picture:** the box found, 10.8 / Popper, VPX now, and the new DMD each have a checkbox. By default only the new DMD (red) shows, so its lines are easy to see; your choice is remembered. The small pictures in the list still show all of them.
- **Better detection on dark pictures:**
  - A dim grey frame on a dark picture is found, so the DMD no longer runs up into the dark area above it.
  - A frame now wins over a larger dark area that is not closed (Predator: a dark strip above the framed box was taken before).
  - On the same 168 media: 120 tables with a clear box (116 before); the known-good tables did not move.
- The pictures in `dmd-fitter-preview\base` are now plain (the page draws every box on them); the ones zipped for a review still have every box drawn.
- README: in PowerShell, start it as `.\run_fitter.bat`.

## v2026.12.24.10

- **Fixed: the page did nothing in 2026.12.24.9** (the folders stayed empty and Scan did not react): its script stopped at start, because the new popup code ran before a helper it uses was defined. Every build now runs the page's script in a stand-in browser first (`tools/page-test.mjs`): it must start, fill in the settings and send a scan, or the build stops.
- The page's title bar shows the LTek logo to the left of **VPX DMD Fitter** (it links to LTek on GitHub) and the version right after the title.

## v2026.12.24.9

- **Place the DMD by hand in the large picture** (click a table's picture):
  - **Drag the red box** to move it; **drag one edge** to push or pull just that side; **drag outside it** to draw a new box. It works for tables where no box was found too.
  - **Arrow keys** move it 1 px (Shift: 10 px); **Ctrl + arrows** make it wider / narrower, taller / shorter.
  - **Center horizontally** and **Center vertically** on the video, separately.
  - **Back to the detected box** undoes all of it for that table.
  - A box placed by hand is used exactly as placed (the all-tables edge setting does not move it); the per-edge − / + still nudge it. It is saved for the table (`dmd-fitter-adjust.json`) and kept by later scans.
- **Detect again, one table, another way:** Automatic, the dark box, a frame (dark inside, a logo or digits allowed), or a white frame round a bright inside. The choice is saved for that table.
- **Better frame finding:** a frame whose line is broken by a figure or a light standing in front of it is found (JP's IT, Rambo); a frame whose sides glow less than its top and bottom is found. On the same 168 media, 116 tables now have a clear box (107 before); the known-good tables did not move.

## v2026.12.24.8

- **Adjust each edge yourself, and see it at once.**
  - **Move every DMD's edges out by** Top / Right / Bottom / Left (pixels; negative moves an edge in), for all tables (replaces Grow; `--adjust T,R,B,L` on the command line, `--grow` still adds to all four).
  - **Nudge one table** the same way, under its picture, or **click the picture** to open it large with − / + buttons per edge (Shift+click: 5 px), Reset, Apply, and Apply & launch. The red box moves as you change a number; each table's nudge is saved (`dmd-fitter-adjust.json` next to the app) and used by Apply. VPX shows it after Apply, the next time the table starts.
- **Download results (ZIP)** on the page: the pictures with the red DMD as it is now, and the report, in one file to upload for a review.
- **The report (`dmd-fitter-report.csv`) is written into `dmd-fitter-preview`**, by the page's scan too (it wrote none before), with the fitted box, the adjustments and the new position. The pictures the page shows without the red box are in `dmd-fitter-preview\base`.

## v2026.12.24.7

- **A page in the browser.** `run_fitter.bat` with no options opens it (the command line still works with options).
  - **Folders and options** filled in by themselves, each marked found or not: the Tables folder, 10.8's `DmdDevice.ini`, the DMD screen's top-left, ffmpeg; the screen size, **Make every DMD larger by**, **Keep the DMD 4:1**, **Also tick tables that need a look**.
  - **Scan all tables** (or only those with a name) in the background, with a progress bar. It changes nothing.
  - **Tables**, one row each: the preview (blue 10.8 / Popper, purple VPX now, red new), the three positions, the method and why. Filters: Need a look, Clear boxes, Applied, Already right, No box. The clear ones start ticked.
  - **Apply ticked**, **Undo ticked**, and **Launch** on every row (VPX 10.9, not through Popper).
  - **Update & restart**: one button when a newer version is out; the page reloads by itself.
- The page only listens on this PC (127.0.0.1) and every action carries the page's token. The app stops by itself a few minutes after the page is closed (never during a scan).

## v2026.12.24.6

- **The current settings are shown, in the window, the report and the preview:**
  - **10.8 / Popper** (blue): the position VPX 10.8 used when Popper started the table, from 10.8's `DmdDevice.ini` (the table's ROM section, else `[virtualdmd]`), on the DMD screen. The ROM comes from the table's PuP pack folder or its `pinmame\roms`. `DmdDevice.ini` is found next to the VPX install (`--dmddevice` to choose it), the DMD screen's top-left from `VPinballX.ini`'s `ScoreViewDisplay` (`--dmd-origin X,Y`).
  - **VPX 10.9 now** (purple): the PuP pack's `displays.pup` when the table has one (that is the one VPX uses), else `ScoreView.DMD` in the table's `.ini`.
  - The new DMD stays red, the box found green (dark box) or orange (frame).
- Previews are twice as large (640 x 360).

## v2026.12.24.5

From the first run on a real cabinet (175 tables):

- **The DMD fills the box by default.** The 4:1 shape inside the box made most DMDs too small; the measured box matched a hand-tuned position within 2 pixels. `--aspect 4` keeps the old behaviour; `--grow N` makes every DMD N pixels larger on each side (negative: smaller).
- **Frames are found too**, so a logo or score digits drawn inside the box (24, Ghostbusters, F-14, Inspector Gadget) no longer cut it: the inside of the lit frame is used. A white frame round a bright, moving inside is found as well, but only applied with `--force`.
- **A frame with a double line or rounded corners counts as closed.** Before, only 37 of 175 tables were applied; on the same media about 120 now are.
- **Still images (.png, .jpg) are read.** All 12 "ffmpeg could not read the media" were pictures: a seek past their only frame gave nothing.
- The report has a **method** column (dark box, frame, frame-lit); the preview draws a frame in orange.

## v2026.12.24.4

- **The ZIP holds one folder, `vpxfitter`**, so you can copy it to the drive as it is (for example to `C:\vPinball\vpxfitter`). Before, the folder was named after the version. Updates work the same.

## v2026.12.24.3

- **It searches for ffmpeg itself.** After `--ffmpeg`, the `tools` folder and PATH, it now searches the vPin's folders (`PinUPSystem` and the folder above the VPX install, where PinUP Popper puts its copy; then `C:\vPinball`, `C:\ffmpeg`, `C:\Tools` and the program folders), skipping the big table and media folders. It says which one it uses, and stops with a clear message when there is none.
- **It shows what it is doing at once**: the version, the ffmpeg it found, and `[n/N] <table>` for every table. Before, nothing showed until every table was done, so the window looked stuck.
- ffmpeg no longer reads the console (`-nostdin`), which could stall it when it was started from the batch file.

## v2026.12.24.2

- **Launch a table from the app:** `--launch --only "<table>"` starts it in VPX 10.9 (not through Popper) with the Unified install's settings folder; `--apply --launch` applies the DMD position and then starts the table, so you see the result at once. `--list` shows the table folders. A name that matches several tables starts nothing and lists the matches.

## v2026.12.24.1

- First build. Measures each table's `(ScoreView)` FullDMD media for the dark box where the DMD goes and proposes the DMD rectangle on the screen; dry run with a CSV report and preview pictures; `--apply` and `--undo` with a backup of every file; writes `ScoreView.DMD` in the table's `.ini` and the ScoreView entry of a PuP pack's `displays.pup`.
- Updates itself from GitHub (`--check-update`, `--update`), installed by `run_fitter.bat` before Python starts.
