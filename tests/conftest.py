"""Tests keep their projects in a folder of their own, set before the studio is imported."""

import os
import tempfile

os.environ["STUDIO_PROJECTS"] = tempfile.mkdtemp(prefix="studio-tests-")
