# Live: `sigil.live`, `sigil.prompt`

`python -m sigil watch SKETCH` shows a sketch and reads
it again when its file, or a file it imports from beside itself, is
saved. Typed at a terminal it opens a window, where the program for one is
found; everywhere else it serves the sketch at an address for a browser, which it
prints. [*Where a sketch is shown*](#where-a-sketch-is-shown), below, has the ways to say which. Saving does not start the sketch again: the running instance
keeps its data and its clock and takes the new code, and `setup` does
not run. Every class the file defines is changed in place, so instances
of the file's helper classes take their new methods too and stay
instances of the class the file names. Only a restart (the preview's
button, `restart()` at the prompt) runs `finish`, makes a new instance
and runs `setup`. A file that fails to load, or a new version that raises
in `update` or `draw`, or in a function's body or a drawing (a panic in
native code among what it raises), leaves the last code that worked running,
with the error under the frame until a version that draws is saved; time carries on across reloads. The files beside
the sketch are watched meanwhile, one that itself could not be read too, so mending that file is enough. Only
an interrupt or an exit stops the loop. Frames are due a period of `fps`
apart, so a frame that ends late shortens the wait for the next rather
than putting every later one back.

**A sketch that is heavier than the graphics device keeps up with is shown at the
pace of the device.** The device is given a frame only once it is done with the one before
the last, so it has two at most, one that it draws and one that it goes on with. Such a sketch
shows fewer frames a second than its `fps`. What waits to be drawn takes no more memory
the longer it runs, and an interrupt waits for those two frames and no more. The clock goes
on by the time that passed, so what moves is where it is due and is seen in fewer places on
its way; only where a frame takes longer than `sigil.live.CATCH_UP` does it move slower.
All of this holds as well while its frames are refused, for what such a frame
shows before the refusal is drawn all the same.
A sketch whose frames are done within their time waits for none of them. A lower
`--pixel-ratio` has fewer pixels to draw, and so more frames a second.

**A watched sketch is drawn at the size it is shown.** A sheet of 1440 by 8190 units at a
`pixel_ratio` of 2 is 2880 by 16380 pixels, and fitted in a window it is some thousand high. So
whoever shows it, the window or the preview's page, tells how many of the screen's pixels a unit takes there,
`Live.look(0.12)`, and the whole sketch is composed and drawn with that many until it is told
another number. The body does not run again for it. The new picture is of a frame like any other, though,
so the functions under `@use_frame` are called in it, with a `frame.delta` of 0 while the clock stands still, as they
are for a move of the pointer: what moves goes by the delta and not by how often it is called. Zooming in, which the window does, has the frame made finer, up to
the sketch's own `pixel_ratio`; past that the picture is enlarged. However small it is shown,
its longer side has 256 pixels at least, or what its own `pixel_ratio` gives where that is fewer.

A sheet that the graphics device refuses at the size it is shown keeps the last picture on show, with
what was refused in `Live.error`, until it is shown smaller. A save meanwhile is drawn as large as that picture
was, so the edit is seen all the same; only a version that cannot be drawn so either is given up.

A frame has the sketch's own `pixel_ratio` all the same where

- it is a still, a clip or a video, whatever is watched meanwhile;
- `--pixel-ratio` is said, which then holds at every size;
- the frames are written with `--out` or published for other programs with `--syphon`, under a name or none,
  which are given the whole picture, and so is `save(path)` at the prompt;
- the sketch reads the frame before with `previous()`, in anything it shows. A history is of one
  size, and at another it would begin anew.

What a drawing means in pixels and not in units looks otherwise when there are fewer of
them: a hairline, a grain and a screen of fine dots are coarser or fainter on a fitted sheet than in the
still. At the sketch's own size, which Ctrl+1 or Cmd+1 shows in the window, they are as in the still.

**In a sketch that is a function a save changes what was edited, and nothing
else; a restart begins everything over.** What becomes of a save goes by what was
edited:

- *Code that runs later*, a function under `@use_frame` or given to `effect`,
  `on_mount` or `on_cleanup`, a drawing, a function given for a declaration such as
  `background`, the function
  of a computed, or something at the top of the file that only those use, is put in the place of the code that runs. The body is not run
  again: every variable, signal and thing goes on as it is, what is drawn is
  drawn anew, a computed is worked out again, and what `functools.cache` kept of a
  function that answers otherwise now is let go of. A function that no longer reads
  a variable of the body is one of these edits. One that now reads a variable of
  the body that it did not is not: the run there was kept nothing for it to read,
  so the body runs again.
- *What the body ran*, a line of its own or of a component, a function it
  called, or a name at the top of the file that it read, such as the stylesheet
  it gave or a table that `@kind` puts functions in, has the body run again, with the clock going on, so that the edit
  shows. Things are made anew then, and what was assigned to them is not, so they
  start as the body has them. A signal
  takes up the value it had, and so does a plain variable that a later function
  holds, by its name, as a default argument or bound with `partial`, and a name at
  the top of the file. The rows of a list are run for the list as it had become,
  and each goes on with what it had. The steps of a `time_step` are counted on.

**Where the body runs again, the page it shows stays the one it is.** What the new run
answered is matched with what is shown, in the order it stands in or by its `key`, as the
rows of a list are, and only what is another is laid out and painted. The time, the pointer and the
keys go on, and so does what the graphics device keeps from frame to frame. What follows from it:

- A thing with a `transition` moves to the value that a save gave it, as it does to
  one it is assigned, and one that was on its way goes on. What is as it was does not come in again:
  a `starting_style` plays for what the save put on the page.
- What was on its way out, by an `ending_style`, is gone at once, and so is what the save took off the
  page: the run that it was of, and whatever moved it, has ended.
- What follows a live value of the body is painted once more, since that is another value by then, and so is
  what shows a function or an object of a class of the sketch's own files.
- A composition that reads the frame before with `previous()` begins as at first, with nothing before it.
- The first frame waits for the videos in it, as the first of all does.

Where the settings in `@sketch(...)` were edited together with the body, the page is made anew, with what the
device keeps of it, and so is the live value that `use_time()` answers. The clock goes on all the same, and so do the
pointer, the keys and the values handed on. A function under another name or declared at a prompt begins with
no value handed on, on the clock there is; and at a restart, and where another file is opened, that begins at zero too.

What was one object before a save is one after it, in the list a frame function goes
through, in a signal, in the rows that show it and wherever else it is held; and a row whose item
is an object goes on as one whose item is a name does. What a component built up
belongs to the call of it: another put before that, or one taken out, changes nothing
for the others. Those that one call in a loop makes are known by their order, and one
whose call was moved into another function begins anew.

`python -m sigil watch sketches/lists/inner_tower.py` is a list to try both on.

**A file beside the sketch that nobody edited is not run again.** A save of one file runs
that file, every file that imports it, directly or through others, and the sketch's
own. Any other goes on as the module it was, with its constants and with what
`functools.cache` keeps in it, so what is slow to work out is kept over a save by standing in a file of its own. The
picture is the one that the sketch would have were it opened then, so a file is run again as well where that could not
be told:

- something at the top of it is no longer what it was as the file had run, such as a table that the body
  puts things in, a counter or a name that was given another value; or the edited file says that it alters
  something there;
- it reads from elsewhere: a file it opens, or names in a text; the clock; the
  modules `os`, `io`, `pathlib`, `time`, `threading`, `subprocess`, `socket`, `urllib` and those like them; or a module it
  finds by a name made at run time, or takes from `sys.modules`;
- it says `global`, has all the names of another file by `import *`, or imports a file only in a branch that was not taken;
- something it holds cannot be looked into, such as an open file, an `itertools.count`, a
  generator of numpy's or the answers of an `lru_cache` that has a size.

All of them are run where any calls a `seed`, asks a class for its `__subclasses__` or calls a `register` of
something; where a font was registered since, or a picture, a solid or a video that `io.image`, `solids.read` or
`Video` read is another in its file; and at an edit of a file that has a setting of another package be otherwise,
such as `decimal.getcontext().prec = 3`, or registers a font.

What a cached function answered stays where nobody can have altered it: a number, a text, a
picture, or a tuple or a frozen dataclass of those. A list, a dictionary, a `Path` or any other
object is worked out anew at each save, and so is what has something in it, or was asked with
something, of a file that is run again. All that a function answered is, where a function of any of the
files alters what that one goes by, `STATE["scale"] = 3`, since it may have been so for a time only. So have a function that is slow answer with a tuple. A
function that never answers anything is called again too.

A restart, and `render`, `plates` and all else that opens a sketch, runs every file. A sketch that is a class has
the files beside it go on likewise.

**A variable begins anew where the statement that begins it was edited.** With
`count = signal(0)` saved as `count = signal(10)` it is 10, and everything else is
as it was. Statements in the body that fill or change it count too, with the loop
they stand in: `dots.append(...)`, `dots[0].x = 5`, `dot.x = 5` in a loop over the
dots, and `scatter(dots, 9)`, a line that is a call of a function which does so, with
what that function says; a line that only reads it does not. A decorator that puts a
function in a table counts as such a call, and what the function says with it. So does
whatever those statements read: with `names = signal(START)` an edited `START` begins
the names anew. So does an edited `__init__` or field what the class made. A parameter begins with what its call gives
for it, and with its default where that gives nothing. A variable that holds a thing the
body made, a maker such as a `Graphics`, or what is open until it is closed, such
as a file, always has what the new run gave it. A `Feed` is made anew too, and takes over the line
of the one before with what had arrived, as [*Messages from outside*](messages.md) tells. A lock and a
`queue.Queue` are the ones they were, since a thread may be waiting on them.

The version before goes on until the new one has drawn a frame, and its cleanups
run then, once, after the new body has. A new version that raises, in a row or in
its first frame, with values it was given begins anew without them, which is
reported. Only one that fails then too, or is not read, or fails in its body,
is given up: its cleanups run, and the one before it goes on, showing what it showed. After
one that failed in its body the page was never another. After one that failed in its first frame, which had
the page by then, the page is put back as it was, but for what was under way: a `transition` has
arrived, and what was on its way out is gone. Code that was put in
place and fails in its first frame is put back. Either way what the failed version did to
the variables, signals, things and lists that the one before it holds, and to what the files beside
the sketch have at their tops, is put back
with it, so that goes on as if nothing had been saved. A function under another name is
another sketch and begins from its start, and so does one declared at a prompt.

A restart ends the running one, runs the file again from its top as it was last
taken, and starts the clock at zero.

Such a sketch has its functions under `@use_frame` called in every frame, and a
frame in which nothing it shows is another is not drawn: `Live.step` answers
`None`, and the last picture stands. `Live.touch()` has the next one drawn
whatever it shows. A sketch that is a class may draw anything, so each of its
frames is drawn.

`python -m sigil repl [SKETCH]` does the same with a prompt in the
terminal. Statements run between frames, inside the sketch's own
namespace, so changing a name the sketch reads, or the running instance,
shows in the next frame, and declaring a new sketch runs it in its
place. The prompt also knows `self` (the running instance, as its own
methods name it), `session`,
`seek(t)`, `pause()`, `play()`, `restart()` and `save(path)`, which
writes the frame on show as a PNG at the sketch's own size. With no sketch it starts from an empty
one. `save_sketch(name)` keeps the sketch in the sketchbook and
`open_sketch(name)` runs a kept sketch or a sketch file in its place.

## Where a sketch is shown

The window is a program apart, `sigil-window`, which `uv run set_up.py` builds from
`hosts/window` with the rest of the source tree; the package does without it, and
does not come with it when it is installed. `watch` looks for it in this order:

1. what `SIGIL_WINDOW` names, a path or a name on the `PATH`. Nothing else is
   looked for then, and set to nothing it says that there is to be no window;
2. the one this source tree built, at `hosts/window/target/release`;
3. `sigil-window` on the `PATH`.

It opens for a person who typed the command: input, output and errors are all the
terminal's, and the command is a job of its own there, as each line typed at a
shell is, or was started by the `uv run` that is. So a line of a script opens none, though the script is run at a
terminal, and neither does anything piped, captured or started by another program, nor a
program that calls `sigil.cli.main` itself. A script that ends with `exec` on the command puts
the command in its own place, and that counts as typed. Nor does one open by itself where nobody at the terminal
would see it: on Linux with neither `DISPLAY` nor `WAYLAND_DISPLAY` set, and on a Mac or
Windows in a session from another machine, which `SSH_CONNECTION` tells.
A window is also not opened where something is said of the preview or of when to stop: `--open`, `--port`,
`--no-preview`, `--duration` or `--until-eof`. `--window` asks for
one wherever the command is run, and is refused where no program is found;
`--no-window` has the preview and no window. `open` and `repl` never open one.

`watch` then becomes the window program, which runs the sketch with this same
Python, and `--out`, `--syphon`, `--target`, `--pixel-ratio` and `--duration` are handed on to it.
Closing the window or interrupting the command ends both. Where a window would have opened
and no program is found, or the one that is found or named cannot be run, the sketch is served at its address
and one line after that says how to get a window, or what was wrong; with `--window` it is refused instead. A
program that runs and then fails to open a window takes the command with it, and
`--no-window` is the way round it. `python -m sigil info` says which program is found.

A host is anything with `show(drawn, status)`, `events()` and `closed`.
It is shown each frame as a `Drawn` and takes from it what it shows: a
host that shows textures takes `drawn.texture`, a host that shows pixels
asks for `drawn.image()`, and a frame nobody asks the pixels of is never
read back from the device. Among what `events()` answers, `{"type": "view", "pixel_ratio": 0.25}`
says that a unit of the sketch is shown with a quarter of a pixel of the screen, as `Live.look` takes it. The
status says as `pixel_ratio` what the frame was drawn with, and as `finest_pixel_ratio` the most it would be. The
hosts are `sigil.host.preview.Preview` (a
local web page), `sigil.host.file.File` (the latest frame as a PNG,
rewritten in place) and, on a Mac, `sigil.host.syphon.Syphon`, which
offers each frame as the texture it is to every program on the machine
that reads Syphon: `watch SKETCH --syphon [NAME]` adds it, under `NAME`
or else the sketch's name, and the status every other host is shown then
carries `syphon`, the publication's identity, for a viewer that would
sooner read the texture than ask for pixels. The preview reads a frame back only while something
is asking it for pixels, and encodes it apart from the sketch, which goes on drawing meanwhile. Its server answers any program that asks as its
page does: a frame as a PNG or as raw pixels, or its number and size
alone, and input posted back. `sigil-window`,
the program built from `hosts/window`, is such a program, and shows a
sketch in a window of its own, reading its frames as textures where the
sketch publishes them and the window can read them. `watch --until-eof` stops when its
standard input ends, which is how a program that started it takes it
along when it goes, however it goes. With a `--port` that such a program chose, `watch` does not say
the address, which the program knows. The sketch leaves by itself where it can.
One that is still being read, or is in a frame that takes long, is ended after a
second by a small process that is started beside it to keep watch and that
goes when it does.

## Known limits

- In the live preview a key that changes what it types while it is held stays down. The page sends the name of
  the key as it goes down and as it comes up, so `Shift`, `A`, `Shift` let go and then `a` let go leave
  `"A"` in `frame.keys.held` until the sketch is started again, and `A` is not heard any more. It was meant to
  come up by the name it went down by, as in the window. A test should assert that after those
  four on one key of the board nothing is held. Until then ask for both names, or use the window.
- A save begins anew what a component was given where the component is reached through a module that was taken out of its
  package. With `from parts import tower` and `tower.tower(board)`, another colour in `parts/tower.py` begins the `board` of the
  body again, and where it is `from parts.tower import tower` and `tower(board)` it goes on. It was meant to go on both ways, since
  nothing that begins it was edited. A test should assert that a list that a frame function appends to, given to a component by
  the first way, is no shorter after such a save. Until then import a component by its own name.
- What the body puts in a list, a table or an array at the top of a file goes on as it was after a save that edited what it puts
  there. With `INKS = []` at the top, of the sketch's file or of one beside it, a body that says `INKS[:] = ["red"]` and a
  drawing that goes through `INKS`, `"blue"` in place of `"red"` leaves the picture red. It was meant to
  begin anew, as a variable of the body does where a statement that fills it is edited or reads what is: only the
  statements at the top of a file are looked at for a name there, and those of the body are not. A test should assert that the
  picture is that of a sketch opened then, for a list, a dictionary and an array, in the file itself and in one beside it, and where the
  body puts a name there that was edited in another file. Until then have the body make the list and hand it on, or restart.
- Shown live on the graphics device, a page that was put back after a version failed in its first frame, or that a save was
  made over, may have a pixel that is one step of 255 off in a channel from what it was or what a sketch opened then shows. Its
  transcript is the same, and so are its pixels on the CPU and painted as vectors on the device: what is another is which
  parts are shown from textures. It was meant to be the same to the pixel. A test should assert that of a page with a
  blurred part under an `opacity` and a turned one, shown live for a second before the version that fails.
- An object of the body begins anew after a save of something else where one of its methods answers a computed that is shown: of
  `record = Record()` and `text(record.shown(), color=INK)` another `INK` begins the `record` again, and where the text is
  `text(computed(lambda: record.seen()), color=INK)` it goes on. It was meant to go on, since the line only reads it. A test
  should assert that a signal which `record` holds has the value it had after such a save. Until then make the computed in
  the body.
- Saving changes the classes of the sketch's own file in place. A module
  beside it is read afresh instead, so an instance of one of its classes
  keeps its old code until a restart; and a file that now declares a
  sketch class under another name starts that class from `setup`. An
  enumeration in the file that names the same members with the same values
  stays the one it was, its methods too; of one that names others, a member
  held from before the save is none.
- In a sketch that is a function the classes of a module beside it are changed
  in place too, but any edit of such a module has the body run again, though
  only code that runs later was edited. A class written inside a function or
  inside another class is another at each run of the body, so a variable that
  holds one of its objects begins anew.
- What a body ran is told from its text. A function that it handed to
  `computed`, `canvas` or `use_frame` and also called itself is taken for one
  that runs later, and one it asked for by a text, `getattr(self, name)`, is not
  seen. What the body made of either then stands until a restart. So does what the
  body put in a variable by a function that a name only stands for, as with
  `fill = partial(scatter, dots)` and then `fill(9)`: an edit of that line has the
  body run again, and the dots go on as they were. It was meant to begin them anew,
  and a test should assert that there are 9. Until then call `scatter(dots, 9)`.
  A class that its base puts in a table, by `__init_subclass__` or a metaclass, is
  not seen to be in it either, so an edit of one that only the table names is put in
  place and what the body made of it stands; it was meant to have the body run again,
  as one that a decorator registers has.
- A variable that is another at every run, such as `name = random()` in the body or at the top
  of the file, is another while the body runs again, and takes up the value it had only after
  that. So what the body hands it to at once, a process that it starts or a file that it
  writes, has the new one, and a function that runs later reads the old. The two were meant to
  be one. A test should assert that after an edit of a colour in the body, what the body wrote
  down of such a variable is what a function under `@use_frame` reads. Until then make the
  value of something that stays, such as `os.getpid()` or a seed.
- What a version that failed did to an object of another package that is none of
  Python's own containers, an array or a `random.Random`, stays, as does what it drew
  on a `Graphics` or took from a generator, and what it added to a `Path` of a file beside the sketch that it had by way of a
  function or a list and not by its name. It was meant to be as it was before the
  save, and a test should assert that a generator the failed version took one item
  from gives that item next.
- An edited function that only later code calls has the body run again where a
  decorator over it made something else of it than `functools.cache` does or a
  function that calls it and holds nothing more, such as one that keeps what it
  answered in a dictionary, or an object of another package: that may have been made
  of what the function did before.
- Where the body runs again, an object that is none of the sketch's own classes
  and whose method was itself given to be called later, `canvas(chart.draw)`, begins
  anew, since that method is of the new one; one that a function reads by the name
  of its variable, has as a default argument or is bound to with `partial` goes on.
- A file beside the sketch that is imported only as the body or a later function runs is not found, `No module
  named 'ink'`, since the sketch's folder is looked in only while the tops of the files run. Where it is a part of
  a package that a top has imported, `import parts.ink` in the body, it is found, but it is not watched, and neither the next
  save nor a restart runs it again: the text it had when it was first
  imported stays until the program ends. Both were meant to be as any other that the sketch imports. A test
  should assert that a sketch whose body imports such a file opens, and that a save of the file changes the picture. Until
  then import it at the top of the file.
- A file beside the sketch goes on over a save with what it worked out from a setting of another package, where that is made otherwise
  in a way that no edited file says: by a function that was given the package, or in a `with` such as
  `localcontext`. So does what a cached function answered while something it goes by was otherwise for a time, where
  a method of an object or a function of another package did that. Both were meant to be worked out anew. A test should assert
  that a width a cached function worked out inside `with state.scaled(3)`, where `scaled` is a method that sets
  `self.scale` and puts it back, is another once the 3 is a 6. Until then give such a function what it goes by.
- A picture at the top of a file, `PHOTO = io.image("wall.png")`, is the one it was after a save, though another is in
  the file of that name by then: a name at the top goes on with its value while the line that begins it
  is the same. It was meant to be read anew. A test should assert that a save after `wall.png` was
  written again shows what is in it. Until then read it in the body or in a cached function, or restart. A `.gltf` that a
  cached function read stays as well where only a file that it names was written again.
- What a body gave to a member of an enumeration, `Way.UP.used = 1`, is there after every save, though the line
  that gave it is gone, since an enumeration that names what it did goes on as it is. It was meant to begin
  with what its file says. A test should assert that the member has what `__init__` gave it once the line is
  taken out. Until then keep such a thing in a dictionary by the member.
- What an edited file no longer says of a function or a class of another file is still so: a function
  that it gave to a `singledispatch` answers for its class after its `@wide.register` was taken out, and a class that was
  taken out of it, or that stands in the sketch's own file and was edited, is among the `__subclasses__()` of its base as it
  was. They were meant to be as in a sketch opened then. A test should assert that the picture is that of a fresh
  one after each of the three. Until then restart.
- A sketch that is watched is one picture for everyone who shows it, at the size told last. Two
  viewers of one address that show it at two sizes both have the size of whichever changed its view last,
  and one that has gone leaves its own behind until another tells of a view.
- The first frame of a watched sketch is drawn at its own `pixel_ratio`, since nobody can say how
  large it is shown before its size is known. What the device keeps by size it keeps for eight pictures more, so
  a sketch that then stands still holds the textures of that first size for as long as it does. They
  were meant to go with the size. A test should assert that after a change of view and one picture
  the device has no texture of the size before but the one that is still shown. Until then give a sheet too large for the device a
  `--pixel-ratio`.
- The live preview sends each frame to a browser or a window through
  the CPU: it shows a sketch as it is edited, not at the pace of a
  window that shares the sketch's device.
