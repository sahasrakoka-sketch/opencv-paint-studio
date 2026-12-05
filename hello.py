
import cv2 as cv
import numpy as np
import tkinter as tk
from tkinter import colorchooser
import math


# =========================================================
# 1. APPLICATION SETTINGS
# =========================================================

WINDOW_NAME = "My Paint App"

WIDTH = 1100
HEIGHT = 600
TOOLBAR_HEIGHT = 80

CANVAS_BG_LIGHT = (250, 250, 250)
CANVAS_BG_DARK = (35, 35, 35)

dark_mode = False
background = CANVAS_BG_LIGHT

canvas = np.full(
    (HEIGHT, WIDTH, 3),
    background,
    dtype=np.uint8
)

current_tool = "Brush"
selected_color = (30, 30, 30)
stroke_size = 4
font_size = 0.8

drawing = False
last_point = None
mouse_position = (-100, -100)

# Fountain pen state
previous_thickness = None


# =========================================================
# 2. TEXT STATE
# =========================================================

text_box = None
text_content = ""
text_start = None
text_dragging = False
text_editing = False


# =========================================================
# 3. TOOLBAR LAYOUT
# =========================================================

TOOLBAR_BG = (239, 238, 235)
TOOLBAR_LINE = (210, 208, 204)

TOOL_BUTTONS = {
    "Fountain": (335, 40),
    "Brush": (390, 40),
    "Pen": (445, 40),
    "Highlighter": (500, 40),
    "Eraser": (555, 40),
    "Text": (610, 40),
}

PALETTE = [
    (35, 35, 35),
    (105, 105, 105),
    (185, 185, 185),
    (200, 110, 20),
    (65, 65, 220),
    (55, 145, 45),
    (40, 165, 220),
]

PALETTE_POSITIONS = [
    (665 + i * 42, 40)
    for i in range(len(PALETTE))
]

ADD_COLOR_POSITION = (960, 40)

STROKE_MINUS_POSITION = (1010, 40)
STROKE_PLUS_POSITION = (1060, 40)

THEME_POSITION = (1080, 15)
CLEAR_POSITION = (35, 40)


# =========================================================
# 4. HELPER FUNCTIONS
# =========================================================

def get_text_color():

    return (
        (245, 245, 245)
        if dark_mode
        else (25, 25, 25)
    )


def draw_centered_text(
    image,
    text,
    center,
    scale=0.45,
    color=(40, 40, 40),
    thickness=1
):

    size = cv.getTextSize(
        text,
        cv.FONT_HERSHEY_SIMPLEX,
        scale,
        thickness
    )[0]

    x = center[0] - size[0] // 2
    y = center[1] + size[1] // 2

    cv.putText(
        image,
        text,
        (x, y),
        cv.FONT_HERSHEY_SIMPLEX,
        scale,
        color,
        thickness,
        cv.LINE_AA
    )


def inside_circle(x, y, center, radius):

    return (
        (x - center[0]) ** 2
        + (y - center[1]) ** 2
        <= radius ** 2
    )


def inside_rect(x, y, rect):

    x1, y1, x2, y2 = rect

    return (
        x1 <= x <= x2
        and y1 <= y <= y2
    )


def select_tool(tool):

    global current_tool

    if text_editing:
        commit_text()

    current_tool = tool


# =========================================================
# 5. FOUNTAIN PEN MATHEMATICS
# =========================================================

def calculate_fountain_thickness(
    previous_point,
    current_point
):

    global previous_thickness

    # Extract coordinates
    x1, y1 = previous_point
    x2, y2 = current_point

    # Calculate movement
    dx = x2 - x1
    dy = y2 - y1

    # Ignore zero-length movement
    if dx == 0 and dy == 0:

        if previous_thickness is None:
            return 2

        return int(round(previous_thickness))

    # Calculate movement angle in radians
    angle = math.atan2(dy, dx)

    # Thickness limits
    minimum_thickness = 2

    maximum_thickness = max(
        minimum_thickness,
        stroke_size * 3
    )

    # Calculate target thickness from direction
    target_thickness = minimum_thickness + (
        maximum_thickness - minimum_thickness
    ) * abs(math.sin(2 * angle))

    # Initialise thickness at the beginning of a stroke
    if previous_thickness is None:

        previous_thickness = minimum_thickness

    # Smooth transition
    smoothing_factor = 0.25

    current_thickness = previous_thickness + (
        smoothing_factor
        * (target_thickness - previous_thickness)
    )

    # Save thickness for the next segment
    previous_thickness = current_thickness

    return max(
        1,
        int(round(current_thickness))
    )


def draw_fountain_stroke(
    previous_point,
    current_point
):

    thickness = calculate_fountain_thickness(
        previous_point,
        current_point
    )

    # Draw the stroke
    cv.line(
        canvas,
        previous_point,
        current_point,
        selected_color,
        thickness,
        cv.LINE_AA
    )

    # Create a rounded connection at the endpoint
    cv.circle(
        canvas,
        current_point,
        max(1, thickness // 2),
        selected_color,
        -1,
        cv.LINE_AA
    )


# =========================================================
# 6. DRAW TOOLBAR
# =========================================================

def draw_toolbar(display):

    # Toolbar background
    cv.rectangle(
        display,
        (0, 0),
        (WIDTH, TOOLBAR_HEIGHT),
        TOOLBAR_BG,
        -1
    )

    cv.line(
        display,
        (0, TOOLBAR_HEIGHT),
        (WIDTH, TOOLBAR_HEIGHT),
        TOOLBAR_LINE,
        2
    )

    # -----------------------------------------------------
    # DRAWING TOOLS
    # -----------------------------------------------------

    for tool, center in TOOL_BUTTONS.items():

        x, y = center

        if current_tool == tool:

            cv.circle(
                display,
                center,
                23,
                (215, 220, 225),
                -1
            )

            cv.circle(
                display,
                center,
                23,
                (150, 155, 160),
                1
            )

        if tool == "Fountain":

            points = np.array([
                [x, y - 13],
                [x - 10, y + 9],
                [x, y + 5],
                [x + 10, y + 9]
            ], dtype=np.int32)

            cv.polylines(
                display,
                [points],
                True,
                (65, 65, 65),
                2,
                cv.LINE_AA
            )

            cv.line(
                display,
                (x, y - 10),
                (x, y + 7),
                (65, 65, 65),
                1
            )

            cv.circle(
                display,
                (x, y + 5),
                2,
                (65, 65, 65),
                -1
            )

        elif tool == "Brush":

            cv.line(
                display,
                (x - 9, y + 8),
                (x + 8, y - 9),
                (65, 65, 65),
                4
            )

            cv.circle(
                display,
                (x + 8, y - 9),
                3,
                (65, 65, 65),
                -1
            )

        elif tool == "Pen":

            points = np.array([
                [x - 10, y + 9],
                [x + 9, y - 10],
                [x + 13, y - 5],
                [x - 5, y + 13]
            ], dtype=np.int32)

            cv.polylines(
                display,
                [points],
                True,
                (65, 65, 65),
                2
            )

        elif tool == "Highlighter":

            cv.line(
                display,
                (x - 10, y + 8),
                (x + 8, y - 8),
                (180, 145, 65),
                8
            )

        elif tool == "Eraser":

            points = np.array([
                [x - 10, y + 4],
                [x - 2, y - 10],
                [x + 11, y + 1],
                [x + 3, y + 12]
            ], dtype=np.int32)

            cv.polylines(
                display,
                [points],
                True,
                (90, 90, 90),
                2
            )

        elif tool == "Text":

            draw_centered_text(
                display,
                "T",
                center,
                0.8,
                (65, 65, 65),
                2
            )

    # -----------------------------------------------------
    # COLOUR PALETTE
    # -----------------------------------------------------

    for i, color in enumerate(PALETTE):

        center = PALETTE_POSITIONS[i]

        cv.circle(
            display,
            center,
            11,
            color,
            -1
        )

        cv.circle(
            display,
            center,
            12,
            (160, 160, 160),
            1
        )

        if selected_color == color:

            cv.circle(
                display,
                center,
                17,
                (80, 80, 80),
                2
            )

    # -----------------------------------------------------
    # CUSTOM COLOUR
    # -----------------------------------------------------

    x, y = ADD_COLOR_POSITION

    cv.circle(
        display,
        (x, y),
        12,
        (235, 235, 235),
        -1
    )

    cv.circle(
        display,
        (x, y),
        12,
        (155, 155, 155),
        1
    )

    draw_centered_text(
        display,
        "+",
        (x, y),
        0.6,
        (65, 65, 65),
        1
    )

    # -----------------------------------------------------
    # STROKE CONTROLS
    # -----------------------------------------------------

    draw_centered_text(
        display,
        "-",
        STROKE_MINUS_POSITION,
        0.65,
        (65, 65, 65),
        2
    )

    draw_centered_text(
        display,
        str(stroke_size),
        (1035, 40),
        0.45,
        (50, 50, 50),
        1
    )

    draw_centered_text(
        display,
        "+",
        STROKE_PLUS_POSITION,
        0.65,
        (65, 65, 65),
        2
    )

    cv.circle(
        display,
        (1035, 62),
        max(2, min(stroke_size, 12)),
        (80, 80, 80),
        -1
    )

    draw_centered_text(
        display,
        "SIZE",
        (1035, 15),
        0.25,
        (100, 100, 100)
    )

    # -----------------------------------------------------
    # DARK / LIGHT MODE
    # -----------------------------------------------------

    x, y = THEME_POSITION

    if dark_mode:

        button_color = (225, 225, 225)
        symbol_color = (35, 35, 35)
        mode_label = "L"

    else:

        button_color = (65, 65, 65)
        symbol_color = (255, 255, 255)
        mode_label = "D"

    cv.circle(
        display,
        (x, y),
        11,
        button_color,
        -1
    )

    cv.circle(
        display,
        (x, y),
        12,
        (150, 150, 150),
        1
    )

    draw_centered_text(
        display,
        mode_label,
        (x, y),
        0.35,
        symbol_color,
        1
    )

    # -----------------------------------------------------
    # CLEAR BUTTON
    # -----------------------------------------------------

    x, y = CLEAR_POSITION

    cv.circle(
        display,
        (x, y),
        16,
        (220, 220, 220),
        -1
    )

    cv.circle(
        display,
        (x, y),
        16,
        (150, 150, 150),
        1
    )

    draw_centered_text(
        display,
        "C",
        (x, y),
        0.45,
        (50, 50, 50),
        2
    )

    # -----------------------------------------------------
    # CLEAR BUTTON TOOLTIP
    # -----------------------------------------------------

    mx, my = mouse_position

    if inside_circle(
        mx, my, CLEAR_POSITION, 20
    ):

        tooltip_x = CLEAR_POSITION[0]
        tooltip_y = 83

        cv.rectangle(
            display,
            (tooltip_x, tooltip_y),
            (tooltip_x + 205, tooltip_y + 27),
            (55, 55, 55),
            -1
        )

        cv.putText(
            display,
            "Clear everything (Shortcut: C)",
            (tooltip_x + 6, tooltip_y + 19),
            cv.FONT_HERSHEY_SIMPLEX,
            0.38,
            (255, 255, 255),
            1,
            cv.LINE_AA
        )


# =========================================================
# 7. CUSTOM COLOUR PICKER
# =========================================================

def add_custom_color():

    global selected_color

    root = tk.Tk()
    root.withdraw()

    chosen = colorchooser.askcolor(
        title="Choose your drawing colour"
    )

    root.destroy()

    if chosen and chosen[0]:

        r, g, b = chosen[0]

        new_color = (
            int(b),
            int(g),
            int(r)
        )

        if new_color not in PALETTE:

            PALETTE.append(new_color)

            PALETTE_POSITIONS.append(
                (665 + (len(PALETTE) - 1) * 42, 40)
            )

        selected_color = new_color


# =========================================================
# 8. TEXT WRAPPING
# =========================================================

def wrap_text(text, max_width, scale):

    lines = []

    for paragraph in text.split("\n"):

        words = paragraph.split(" ")
        current_line = ""

        for word in words:

            test = (
                word if not current_line
                else current_line + " " + word
            )

            width = cv.getTextSize(
                test,
                cv.FONT_HERSHEY_SIMPLEX,
                scale,
                1
            )[0][0]

            if width <= max_width or not current_line:

                current_line = test

            else:

                lines.append(current_line)
                current_line = word

        lines.append(current_line)

    return lines


# =========================================================
# 9. TEXT PREVIEW
# =========================================================

def draw_text_preview(display):

    if text_box is None:
        return

    x1, y1, x2, y2 = text_box

    cv.rectangle(
        display,
        (x1, y1),
        (x2, y2),
        (0, 160, 220),
        1
    )

    lines = wrap_text(
        text_content,
        max(20, x2 - x1 - 12),
        font_size
    )

    y = y1 + 25

    for line in lines:

        if y > y2 - 5:
            break

        cv.putText(
            display,
            line,
            (x1 + 6, y),
            cv.FONT_HERSHEY_SIMPLEX,
            font_size,
            selected_color,
            1,
            cv.LINE_AA
        )

        y += int(25 * font_size)


# =========================================================
# 10. COMMIT AND CANCEL TEXT
# =========================================================

def commit_text():

    global text_box, text_content, text_editing

    if text_box is None:
        return

    x1, y1, x2, y2 = text_box

    if x2 - x1 < 20 or y2 - y1 < 20:

        text_box = None
        text_content = ""
        text_editing = False
        return

    lines = wrap_text(
        text_content,
        max(20, x2 - x1 - 12),
        font_size
    )

    y = y1 + 25

    for line in lines:

        if y > y2 - 5:
            break

        cv.putText(
            canvas,
            line,
            (x1 + 6, y),
            cv.FONT_HERSHEY_SIMPLEX,
            font_size,
            selected_color,
            1,
            cv.LINE_AA
        )

        y += int(25 * font_size)

    text_box = None
    text_content = ""
    text_editing = False


def cancel_text():

    global text_box, text_content, text_editing

    text_box = None
    text_content = ""
    text_editing = False


# =========================================================
# 11. CLEAR CANVAS
# =========================================================

def clear_canvas():

    global canvas

    canvas = np.full(
        (HEIGHT, WIDTH, 3),
        background,
        dtype=np.uint8
    )


# =========================================================
# 12. DARK / LIGHT THEME
# =========================================================

def change_theme():

    global dark_mode, background, canvas

    old_background = background

    dark_mode = not dark_mode

    background = (
        CANVAS_BG_DARK
        if dark_mode
        else CANVAS_BG_LIGHT
    )

    mask = cv.inRange(
        canvas,
        np.array(old_background, dtype=np.uint8),
        np.array(old_background, dtype=np.uint8)
    )

    canvas[mask > 0] = background


# =========================================================
# 13. MOUSE CALLBACK
# =========================================================

def mouse_callback(event, x, y, flags, param):

    global drawing, last_point
    global selected_color, stroke_size
    global text_box, text_content
    global text_start, text_dragging
    global text_editing, mouse_position
    global previous_thickness

    mouse_position = (x, y)

    # -----------------------------------------------------
    # MOUSE DOWN
    # -----------------------------------------------------

    if event == cv.EVENT_LBUTTONDOWN:

        if y <= TOOLBAR_HEIGHT:

            # Clear button
            if inside_circle(
                x, y, CLEAR_POSITION, 20
            ):

                clear_canvas()
                cancel_text()
                return

            # Select tool
            for tool, center in TOOL_BUTTONS.items():

                if inside_circle(x, y, center, 25):

                    select_tool(tool)
                    return

            # Select colour
            for i, center in enumerate(PALETTE_POSITIONS):

                if inside_circle(x, y, center, 17):

                    selected_color = PALETTE[i]
                    return

            # Custom colour
            if inside_circle(
                x, y, ADD_COLOR_POSITION, 17
            ):

                add_custom_color()
                return

            # Decrease stroke size
            if inside_circle(
                x, y, STROKE_MINUS_POSITION, 20
            ):

                stroke_size = max(1, stroke_size - 1)
                return

            # Increase stroke size
            if inside_circle(
                x, y, STROKE_PLUS_POSITION, 20
            ):

                stroke_size = min(40, stroke_size + 1)
                return

            # Theme button
            if inside_circle(
                x, y, THEME_POSITION, 16
            ):

                change_theme()
                return

            return

        cy = y - TOOLBAR_HEIGHT

        if cy < 0 or cy >= HEIGHT:
            return

        # Commit existing text when clicking outside it
        if text_editing:

            if text_box is not None:

                x1, y1, x2, y2 = text_box

                if inside_rect(
                    x, cy, (x1, y1, x2, y2)
                ):

                    return

            commit_text()

        # Create a text box
        if current_tool == "Text":

            text_start = (x, cy)
            text_box = (x, cy, x, cy)

            text_content = ""
            text_dragging = True
            text_editing = False

            return

        # Start a new drawing stroke
        drawing = True
        last_point = (x, cy)

        # Reset fountain pen thickness for a new stroke
        previous_thickness = None

    # -----------------------------------------------------
    # MOUSE MOVE
    # -----------------------------------------------------

    elif event == cv.EVENT_MOUSEMOVE:

        if drawing and last_point is not None:

            cy = y - TOOLBAR_HEIGHT

            if cy < 0 or cy >= HEIGHT:
                return

            current_point = (x, cy)

            # Eraser
            if current_tool == "Eraser":

                cv.line(
                    canvas,
                    last_point,
                    current_point,
                    background,
                    max(10, stroke_size * 3),
                    cv.LINE_AA
                )

            # Highlighter
            elif current_tool == "Highlighter":

                overlay = canvas.copy()

                cv.line(
                    overlay,
                    last_point,
                    current_point,
                    selected_color,
                    max(12, stroke_size * 3),
                    cv.LINE_AA
                )

                cv.addWeighted(
                    overlay,
                    0.40,
                    canvas,
                    0.60,
                    0,
                    canvas
                )

            # Fountain Pen
            elif current_tool == "Fountain":

                draw_fountain_stroke(
                    last_point,
                    current_point
                )

            # Normal Pen
            elif current_tool == "Pen":

                cv.line(
                    canvas,
                    last_point,
                    current_point,
                    selected_color,
                    max(1, stroke_size // 2),
                    cv.LINE_AA
                )

            # Brush
            else:

                cv.line(
                    canvas,
                    last_point,
                    current_point,
                    selected_color,
                    stroke_size,
                    cv.LINE_AA
                )

            last_point = current_point

        # Resize text box
        if text_dragging and text_start is not None:

            cy = max(
                0,
                min(HEIGHT - 1, y - TOOLBAR_HEIGHT)
            )

            x1, y1 = text_start

            text_box = (
                min(x1, x),
                min(y1, cy),
                max(x1, x),
                max(y1, cy)
            )

    # -----------------------------------------------------
    # MOUSE UP
    # -----------------------------------------------------

    elif event == cv.EVENT_LBUTTONUP:

        if drawing:

            drawing = False
            last_point = None
            previous_thickness = None

        if text_dragging:

            text_dragging = False

            if text_box is not None:

                x1, y1, x2, y2 = text_box

                if (
                    x2 - x1 >= 20
                    and y2 - y1 >= 20
                ):

                    text_editing = True


# =========================================================
# 14. START APPLICATION
# =========================================================

cv.namedWindow(
    WINDOW_NAME,
    cv.WINDOW_AUTOSIZE
)

cv.setMouseCallback(
    WINDOW_NAME,
    mouse_callback
)

print("Paint application started!")
print("--------------------------------")
print("Fountain = Direction-based calligraphy")
print("Brush = Normal brush")
print("Pen = Thin pen")
print("Highlighter = Transparent strokes")
print("Eraser = Erase drawings")
print("Text = Type inside a drawn box")
print("C = Clear canvas (only outside text editing)")
print("D = Switch theme")
print("Q = Quit")
print("--------------------------------")


# =========================================================
# 15. MAIN APPLICATION LOOP
# =========================================================

while True:

    display = np.full(
        (HEIGHT + TOOLBAR_HEIGHT, WIDTH, 3),
        TOOLBAR_BG,
        dtype=np.uint8
    )

    # Display canvas
    display[
        TOOLBAR_HEIGHT:TOOLBAR_HEIGHT + HEIGHT,
        :
    ] = canvas

    # Text preview
    if text_box is not None:

        preview = display[
            TOOLBAR_HEIGHT:TOOLBAR_HEIGHT + HEIGHT,
            :
        ]

        draw_text_preview(preview)

    # Draw toolbar
    draw_toolbar(display)

    cv.imshow(
        WINDOW_NAME,
        display
    )

    key = cv.waitKey(20) & 0xFF

    # -----------------------------------------------------
    # TEXT INPUT HAS PRIORITY
    # -----------------------------------------------------

    if text_editing:

        if key == 13:

            # Enter = New line
            text_content += "\n"

        elif key == 8:

            # Backspace = Delete character
            text_content = text_content[:-1]

        elif key == 27:

            # Escape = Cancel text
            cancel_text()

        elif 32 <= key <= 126:

            # Accept normal characters
            # C, D, Q and other characters work here
            text_content += chr(key)

    # -----------------------------------------------------
    # GLOBAL SHORTCUTS
    # Only work outside text editing
    # -----------------------------------------------------

    else:

        if key in (ord("q"), ord("Q")):

            break

        elif key in (ord("c"), ord("C")):

            clear_canvas()
            cancel_text()

        elif key in (ord("d"), ord("D")):

            change_theme()


# =========================================================
# 16. CLOSE APPLICATION
# =========================================================

cv.destroyAllWindows()
