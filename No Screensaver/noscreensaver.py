import pyautogui

# One keep-awake step: wait, then click once so the computer sees activity.
WAIT_SECONDS = 40           # how long to wait before each click
CLICK_POSITION = (50, 400)  # where to click: (x, y) in pixels, near the left edge of the screen


def keep_awake_step():
    """Wait WAIT_SECONDS seconds, then click once at CLICK_POSITION."""
    pyautogui.sleep(WAIT_SECONDS)
    pyautogui.click(*CLICK_POSITION)


# A infinite loop: repeat the step until the user presses Ctrl+C
while 1>0:
    keep_awake_step()
