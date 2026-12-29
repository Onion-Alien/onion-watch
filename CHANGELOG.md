# Changelog

What changed between releases, for the release notes. Newest first.

## Unreleased

- **Adding a big picture no longer freezes the window.** A cut of a whole 4K game could hold the app up for several seconds while its picture was saved. It's now saved in the background, about three times as fast, and the window keeps drawing meanwhile. The same goes for swapping a picture, copying a trigger and loading a trigger pack. Pictures are still kept pixel for pixel.
- **Starting to watch no longer freezes the window** while big pictures are read, and neither does opening the app with watching on. The window keeps drawing until they're ready.
- Arabic: a sentence that starts with a name in Latin letters ("Onion Watch", a trigger's name) reads right to left like the rest, its full stop where it belongs, and a trigger's name in Latin letters sits beside its picture.
- A half-saved picture left behind by an app that was ended while saving is now cleared out the next time it opens.

## 0.13.6 (2026-12-14)

- **Games that came out black behind other windows are now seen.** Some games (DirectX 12, Vulkan) can't draw themselves when Watch asks, so their window came out black once you alt-tabbed away. Watch now takes those from Windows' own copy of the window instead, the same way Discord's screen share and OBS's *Window Capture* do. It still only looks: nothing is loaded into the game, its memory isn't read and no keys are sent. It needs Windows 11, where it can turn off the yellow "being recorded" border (Windows 10 can't, so there it works as before). A minimized game still can't be seen: Windows stops drawing it.
- **"Any size" no longer goes off on look-alikes.** A picture found smaller or bigger than you cut it is now checked again in full detail before it counts. A name badge (a round icon and a name) kept playing every few seconds on a web page's file list, which only has folder icons and file names in the same layout.
- Inside Onion Board, the Settings tab no longer shows an error when it closes, and removing the add-on now frees its tab instead of keeping it in memory.

## 0.13.5 (2026-11-12)

- *Count me in* now sends its anonymous count to the project's own count server, the same one Onion Board uses, instead of GoatCounter. It counts the same things as before, plus whether it's Windows 10 or 11, and switching it off still sends nothing that tells you apart. The *GoatCounter privacy policy* link is gone from *What Count me in sends*.

## 0.13.4 (2026-11-10)

- German now says *du* everywhere, like Onion Board, and the new-trigger steps read naturally: *a bar runs low* is *Ein Balken wird knapp*, a game's bar is always *Balken*, and *YOU DIED* is *DU BIST gestorben*.
- **The trigger sentence now says plainly what it watches.** Its choices are *a picture shows up*, *a picture goes away*, *something moves*, *nothing moves* and *a bar runs low*, the same names as on the new-trigger tiles. The area button sits right after the window and says *Area: whole window* or *Area: your box*, and the hint under it says triggers keep watching while the game is behind other windows (just not while it's minimized). A window that can't be copied now says to pick its screen under Look in instead.
- German now says *du* everywhere, the same as Onion Board, and uses the same words for triggers and the new-trigger steps.

## 0.13.3 (2026-11-07)

- **Triggers no longer stop for good when a game remakes its window:** a game that closed its window and opened a new one straight away (a quick restart, or switching to full screen) left its triggers waiting forever. They now follow the new window.
- **A picture that stays on screen now plays again** each time *Rest after playing* ends, until it goes away. Set no rest to have it play once. A sound still playing is left to finish while the picture stays up; a picture that goes and comes back starts the sound again, so quick appearances are no longer dropped while the last sound plays.
- **A trigger whose picture stayed on screen could never play again,** even after stopping and starting watching or lowering its match. Starting to watch again, or changing its match, pictures or place, now lets it play again (after its rest).
- **Watching now starts looking straight away.** Setting up the pictures counted against the processor limit, so right after you started watching or edited a trigger, Watch could stop looking for several seconds and wrongly warn that triggers are checked only every few seconds.
- **Cutting a picture from a moving game now keeps the learned cut-out more often.** Watch could throw it away when the rectangle happened to match during the cut, then miss the picture once the scene moved on.
- The warning that triggers are checked only every few seconds now shows only when checks are more than 2 seconds apart (it was half a second), so it no longer pushes the page down for a single picture on a slower PC.
- The Triggers page no longer jumps for a moment when the screen capture drops out briefly (something going fullscreen, a Windows prompt). *Waiting for the screen to come back* now shows only if the screen stays gone for 5 seconds.
- Switching theme now recolours the trigger cards straight away. Their Play chip, When and In boxes and picture well kept the old theme's colours until a restart, and the sound's name could be unreadable.
- The sound menu on a trigger card has a gap between its rows and the scroll bar, and the bar's strip matches the rows.
- Hoot moves again when an app's Lite mode is turned off, without a restart. His wings now go in front of what he wears round his neck when he begs, and his firework burst and sparkler fit inside his picture.
- The pink theme is now called Bubblegum.
- **Uninstalling can remove everything:** it now asks whether to delete your triggers, pictures, sounds and settings too (No keeps them; Yes puts them in the Recycle Bin). [docs/PRIVACY.md](docs/PRIVACY.md) says in plain words what the app reads, sends and adds to your PC.
- *Count me in* no longer says it never sends your IP address: any web request carries one, so it now says it never sends your name or device info.
- The app no longer carries PortAudio's unused ASIO and other-system builds (the ASIO ones are made with an SDK that isn't open source), and its third-party notices now credit the MinGW-w64 runtime and Unicode's language names.
- Onion Watch is now fully open source, under the GNU GPL v3 or later (it was MIT with an extra rule against selling it). Releases made before this keep their old license.

## 0.13.2 (2026-10-30)

- **No more freezes with a big sound library:** every trigger card's "+ Add sound" box
  used to hold every sound in the board, refilled one by one whenever the sounds
  changed. With thousands of sounds that froze the window, inside Onion Board for
  10 seconds to over 2 minutes. The box now just hands the sounds to its menu.
- **No double sounds when a window is resized:** a game redrawing itself at a new size,
  or a copy of the window taken mid-resize, made a picture look gone for a moment, so
  its trigger went off again (or a "goes away" trigger went off for nothing). And a
  picture that was up across a resize and went soon after is now still caught.
- **A trigger with an area only looks in its area:** one watching for a picture at any
  size could go off on that picture turning up somewhere else in the window.
- **Many cut-outs up at once all get their turn:** with more than two showing, the same
  ones took the close checks every time, so the rest never went off (or went off twice).
- **A cut a hair too wide no longer goes off twice:** a rectangle that took in a sliver
  of the scenery beside the picture could count as gone for one check when the scenery
  changed.
- **Fixed an error when closing a trigger card** while its Chances bar was still moving.

## 0.13.1 (2026-10-22)

- **Several copies of one game:** when you close one copy and start it again, its
  triggers now follow that copy. Before, it came back as the newest copy, so its
  triggers watched another copy (and that copy's pictures set them off).
- **Pictures that sat plainly in a game window are caught at once:** some bigger
  pictures, ones with a sharp edge or mark in them, were taken for a look-alike
  for a few seconds before they counted, so one that showed for only 2 or 3 seconds
  could be missed. They now go off on the first check that sees them.

## 0.13.0 (2026-10-18)

- **Limited-edition Halloween theme:** pumpkin orange and witch purple with cobwebs,
  Hoot in a witch's hat, and the logo carved into a jack-o'-lantern whose eye still
  glows and looks around. It's the first card in Settings > Appearance: use it by
  31 October and it's yours to keep; after that it's gone.
- **Settings > Appearance:** Textured or Plain now sits on the Themes tab, and the theme
  cards widen to fill each row with even gaps.
- **The version under the name:** the header now says "by Onion Alien · v0.13.0" (the
  version you have), as Onion Board's does.
- **No more double sounds when a game's picture blinks dark:** if a window's capture
  came out black for a moment while a picture stayed up, its trigger went off again
  when the picture came back. It now plays once, however often the capture blinks.
- **A game restarted with its picture up plays it again:** if a watched window closed
  while a trigger's picture showed and came back showing it, the trigger stayed quiet
  until the picture went away once. A window that closes and opens again now counts
  as a fresh start (the cooldown still holds).

## 0.12.0 (2026-10-17)

- **Hoot on every theme card:** each theme in Settings > Appearance shows Hoot dressed
  for that theme, waving hello.
- **Smoother all round:** switching themes fades over instead of flashing half-styled
  for a moment; the start-up hop, the logo and the live score bars move smoothly
  instead of jumping.
- A click on the logo gives it a little wobble, like Onion Board's.

## 0.11.4 (2026-10-16)

- **Fewer wrong sounds after alt-tabbing out of a fullscreen game:** Windows can
  hand back an old picture of the game once, from before you went fullscreen, so a
  trigger could go off for something long gone. That copy is skipped now.

## 0.11.3 (2026-10-16)

- **Fewer wrong sounds:** a small match now has to look like the picture all the
  way down, not just on the whole, so a picture is no longer "found" on something
  that only shares its outline (a bright bar over a dark panel, say).
- A game that stops responding no longer holds up the triggers of your other games
  until it answers again.
- A game restored from minimized no longer sets off a trigger for something that
  went away while it was minimized: Windows hands back the old picture once, and
  that copy is skipped now.
- The View box says "Cards (too narrow)" when List and editor is picked but the
  window is too narrow for it, instead of "List and editor" over a page of cards.

## 0.11.2 (2026-10-15)

- **New trigger:** "A bar runs low", "A chat line changes" and "Everything stops
  moving" now get their own step 2 in the same pop-up, like "Something shows up" and
  "Something goes away", instead of jumping straight to the window list. Paste a
  screenshot of the game, drop one in, or take it from the game as it is now; then
  pick the game's window and drag the box round the bar, the chat or the part to
  watch. A screenshot works even while the game is minimized.
- A game switching into (or back into) exclusive fullscreen is seen again within
  about a tenth of a second, instead of after a second and a half.

## 0.11.1 (2026-10-15)

- **Screens with HDR or automatic colour management:** a screen Windows shows in
  HDR, or with Windows 11's automatic colour management (on by default on many new
  laptops), was read far too dark, so screen triggers and fullscreen games there
  matched badly. Its true colours are read now.
- A game in exclusive fullscreen that loses focus but keeps its screen (you clicked
  onto another monitor) is still seen while nothing else is shown over it, instead of
  coming out black.

## 0.11.0 (2026-10-15)

- **Fullscreen games:** a game window you're playing in fullscreen (exclusive or
  borderless) is now read straight off its screen, so exclusive-fullscreen games no
  longer come out black when you watch their window, and it costs less. Alt-tab away
  and the window is copied as before. A screen watched both as a screen and as a
  fullscreen game's window works too.
- *Stay quiet while I'm in that window* now also works for a trigger watching a
  screen: it stays quiet while a fullscreen game you're playing fills that screen.
- Cutting a picture from a game that's minimized or comes out black now says how to
  get one anyway: a game in exclusive fullscreen hides itself when you switch to the
  app, so take a screenshot in the game and paste it.
- With *Max detection: only while away*, a game that switches the screen to another
  resolution no longer counts as you being away, so the extra checks stay off while
  you play.
- **Start watching plays a start-up animation that suits your theme:** a laser sweep
  in the dark red themes, code rain in the terminal ones, neon rings, petals, a sonar
  ping, embers, fireflies, an 8-bit burst, a comic "!", a flashbang, confetti or a
  shine. The logo also has a small idle animation in each theme's style (a breathing
  glow, a shine, a scan line, a neon buzz, fireflies...), stronger while it watches, and
  its eye slowly looks around while it watches.

## 0.10.0 (2026-10-15)

- **Each trigger card reads as a sentence:** *When* [it shows up] *in* [your game] /
  *Play* [sounds] / *Keep playing* [until]. Extra settings you changed show as pills
  with a cross; the rest are in an *Extra settings* pop-up.
- **+ New trigger is the one way in.** It walks you through what to watch for, where
  the picture comes from (paste, drop, a file or cut from the game), the window, then
  the cut or area. A click picks a kind and *Continue* goes on; a double-click still
  goes straight on.
- The + after *Play* opens a menu with a search box and, in Onion Board, your sound
  categories. Sounds already on the trigger are greyed out.
- *Test* on a trigger with no sound to play now opens its sound list instead of doing
  nothing.
- With no triggers yet, the page says what Onion Watch does and needs, and the first
  hint points at *Look in* to pick your game window.
- Area triggers say under the card what can fool them: they work best on the game's own
  window, and some games stop drawing while you're alt-tabbed.
- **Settings → Appearance is laid out like Onion Board's:** your own highlight colour
  and *Textured*, with the same themes, colours and outfits for Hoot as the board's.
- The window, taskbar and tray icons follow your theme's colours.
- Inside Onion Board, the Triggers tab has its owl logo beside Triggers / Log and a
  third tab, **Settings**, with the Watching cards, What's new, feedback and *Remove
  Onion Watch*.
- Outlines are solid everywhere (no more dashed borders), and the Watching settings'
  columns end level.
- Picking a trigger opens faster, and a picked window or cover is remembered properly.

- **The Triggers tab opens about twice as fast in Onion Board.** Opening it made the
  hidden editor of every trigger card, and moved the finished tab into the board twice
  (restyling every part of it each time); now only what shows is made, in place.
- **New Pads view** (View → Pads): every trigger as a pad, its picture over its name, how
  it's doing and its switch, as many to a row as fit, under its category. Click one and it
  opens on the right while the pads keep 30% of the width; drag the bar between them to
  share it out (it's remembered), and the editor's ✕ gives the pads the whole width back.
- **The Triggers page lines up.** With the list and editor side by side, New trigger is
  as wide as the list and the search box starts where the editor does; Start watching
  lines up with the cards' pictures.
- The trigger list keeps a gap from its scroll bar instead of running into it, and its
  cards drop the arrow (clicking one already opens it on the right). Cards that open
  where they are keep their arrow.
- Duplicate has an icon, like Test and Delete next to it.
- Buttons and menu items no longer end in “…”: Cut picture, Profiles, Save to a file and
  the rest read plainly, as in Onion Board. Messages that something is happening keep theirs.
- The app's font is Bahnschrift, the same as Onion Board's.
- A button's icon sits a little apart from its words, as in Onion Board (it was
  squeezed up against Watching), and Watching and Cut picture are equally bold.
- **Light themes: every button and box shows.** Buttons are a shade darker than the
  window, and boxes and drop-downs have a fill instead of white on a white card.
- The main buttons (Cut picture, Watching) get Onion Board's soft gradient and light
  top edge, with the rest of its current look.
- **Same look as Onion Board.** Buttons, boxes, chips and cards are flat with no
  outlines, headings are plain bold, the keyboard focus shows a ring, and the theme
  colours match Board's readability fixes. Trigger cards light up on hover instead of
  getting a coloured outline.
- The watching settings button in the bottom bar has a processor-chip icon instead of
  a second gear, so it doesn't look like the app's Settings.
- Light themes: the buttons and drop-downs on a trigger card have a fill again.
- Loaded inside Onion Board, Onion Watch no longer tries to start a second copy of
  itself as a stand-alone app (Board logged an error about it every time).
- The anonymous daily usage count goes by the day on your PC's clock, not every 24
  hours: using the app in the evening and again the next afternoon counts as two days
  (it used to count as one, and the second looked like a day off). Still one count a day.
- The empty trigger list keeps Hoot and his guidance inside a padded card.

## 0.9.6 (2026-10-09)

- **Roomier Triggers screen.** More space between rows, cards and the list, so it's
  easier to read at a glance.

## 0.9.5 (2026-10-09)

- **+ New trigger button.** Right by the search box: one click makes a trigger that
  watches part of the window, no picture needed (it used to hide in *Add*'s menu).
- **Roomier bottom bar.** More space between *Start watching*, *Cut picture…* and the rest.

## 0.9.4 (2026-10-08)

- **Fewer false alarms on look-alike text.** A cut-out trigger for text with a small
  mark at the end (like "READY?") no longer goes off on the same text without it
  ("READY"). The small, thin mark used to be too faint to count.

## 0.9.3 (2026-10-08)

- **Test shows it's playing.** A card's *Test* now shows in *Playing now* like a
  trigger going off, with its own stop and a working *Stop all*, and the Test button
  says *Stop* while the sound plays. Before, the bar said "Nothing playing" and only
  the board's own Stop all stopped it.
- Fewer hover tips: the ones that only repeated a button's own words are gone.
- **13 more languages**, so every Onion Board language has an Onion Watch one:
  Bahasa Melayu, Čeština, Dansk, Español (Latinoamérica), Filipino, Magyar, Norsk,
  Português (Portugal), Română, Suomi, Svenska, Ελληνικά and Български. A Bulgarian
  board no longer shows an English Triggers tab.
- **Language picker**: Settings → Appearance → Language opens a window of tiles, one
  per language in its own name, with a search (any name, English, or the code).
  *Windows' language* stays the default. The card's title is also in Windows'
  language, and the restart note is in the language picked.
- **Settings look like Onion Board's**: categories on the left (Audio, Alerts,
  Appearance, Updates and privacy, About), cards on the right, theme previews instead
  of a drop-down, and Done at the bottom.
- Inside Onion Board nothing changes: the Triggers tab follows the board's language.
- Inside Onion Board, Hoot's lines, the trigger modes, the ring options and the check
  speeds were always in English whatever the board's language (the board loads the
  add-on's files before it says which language). They follow the board now.
- Hoot's speech bubble goes onto two lines when a translation doesn't fit, instead of
  being cut off.
- Fixed: with a language other than English, pictures in an imported trigger pack
  were lost.

## 0.9.2 (2026-10-07)

- **Lighter Triggers tab**: a closed trigger card makes its editor only when it's
  first opened (about 4x quicker and 3.5x less memory per card), the Log keeps small
  pictures, and the alarm bar, Hoot and the live check rest while nothing needs
  them. Cards look the same.
- **Lighter watching**: with watching off, Onion Watch inside Onion Board no longer loads its
  maths libraries (about half a GB and 18 threads less). Watching keeps its memory
  flat over a long evening, only grabs a window or screen when one of its triggers
  is due, and is quicker on HDR screens and with colour triggers. The app closes
  its sound output after 30 s of silence, and the download is 26 MB smaller.
- One-colour text or icons (a green *READY* against a red one, say) are told apart
  by their colour, so the wrong one no longer sets a trigger off.

## 0.9.1 (2026-10-07)

- **Live chances**: each trigger card shows a small bar filled to how close it is
  to going off right now, with a mark where it fires (green once it's over). A new
  **Chances** button on the Playing now bar opens a window with every trigger's
  chance, closest first.
- Text over a moving scene (HUD text, cut-outs) is found more reliably, with fewer
  false alarms from scenery in other games.
- A card no longer keeps saying "Watching" after you stop watching.
- **14 more languages**: Italiano, Nederlands, Polski, Türkçe, Bahasa Indonesia,
  Tiếng Việt, Українська, العربية (right to left), हिन्दी, ไทย, 简体中文, 繁體中文,
  日本語 and 한국어, the same as Onion Board. Windows in Hong Kong or Macau picks
  Traditional Chinese.
- **Onion Watch in your language**: Deutsch, Español, Français, Português (Brasil)
  and Русский, besides English. Settings → Look → **Language** picks one (*Windows'
  language* by default); *Restart now* shows it. Inside Onion Board the Triggers tab
  follows the board's language.
- Windows grow to fit their text, so longer words aren't cut off.
- Settings from a newer version that this one doesn't know are kept when it saves,
  so going back a version loses nothing.
