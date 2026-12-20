# 1. Claude drives Blender with scripts, not a live connection

**Context.** Claude can reach Blender through a live connector (MCP), which changes whatever scene is open, or by
running Blender from the command line with our own Python.

**Choice.** The command line. A video is a storyboard file plus a library, and every render is built from them.

**Why.** The same files give the same video every time, changes can be reviewed and undone in git, and long renders
run without the Blender window. A live connector can still be added for exploring a scene by hand; what is learned
there goes back into the library.
