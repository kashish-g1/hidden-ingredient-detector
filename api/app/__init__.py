import os

# ONNX Runtime runs our text reader. Unless this is set before it starts, it
# reports how it's used to Microsoft, and leaves an ID on the computer.
os.environ.setdefault("ORT_DISABLE_TELEMETRY", "1")
