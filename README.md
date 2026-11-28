# Mouse Tweaks

A mod that enhances inventory management by adding various functions to the mouse buttons.

## How to build

- `./gradlew -p fabric build`
- `./gradlew -p neoforge build`
- `./gradlew -p forge build`

## Options

- **Shift+RMB Drag Transfers Items** (`ShiftRMBDragTransfer`, off by default): with an empty cursor, hold Shift and
  right-click-drag over slots to shift-click every non-empty slot you pass over, like Shift+LMB drag does.
  The press must start on a slot. The slot you first press on is left to vanilla handling (it is shift-clicked again
  only if you drag back over it). Output slots and the creative inventory screen are skipped.

## Running client gametests

These tests start Minecraft, then fully autonomously emulate input to test Mouse Tweaks functions.

```
./gradlew -p fabric runClientGametest
```

You can run them in a headless mode (no window) with `xvfb-run`:

```
xvfb-run ./gradlew -p fabric runClientGametest
```

## Compatibility

Mouse Tweaks should work with everything based on `AbstractContainerScreen`. If your GUI isn't based
on `AbstractContainerScreen`, or if you want to provide additional compatibility, take a look
at `src/main/java/yalter/mousetweaks/api/`.
