# Measurement

Desktop app for a box measuring station: a rotating platform, two TFmini-S lidars (side and top), a stepper motor and an ESP32. It is built with PySide6, QML / Qt Quick and Qt Quick 3D.

```bash
uv run scanner COM23
```

### Without the station

In a first terminal.

```bash
python3 tests/fake_esp32.py tests/recordings/empty.jsonl tests/recordings/cube.jsonl
```

In a second terminal:

```bash
uv run scanner /tmp/fake-esp32
```
