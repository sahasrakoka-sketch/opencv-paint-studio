
import cv2 as cv
import numpy as np


# ==================================================
# 1. CANVAS AND APPLICATION SETTINGS
# ==================================================

HEIGHT, WIDTH = 600, 900

img = np.zeros((HEIGHT, WIDTH, 3), dtype=np.uint8)
drawing_mask = np.zeros((HEIGHT, WIDTH), dtype=np.uint8)

highlighter_layer = np.zeros_like(img)
highlighter_mask = np.zeros((HEIGHT, WIDTH), dtype=np.uint8)

dark_mode = True
mode = "brush"
current_color = (255, 255, 255)

drawing = False
previous_x, previous_y = -1, -1
mouse_x, mouse_y = -1, -1

toolbar_width = 90


# ==================================================
# 2. BUTTON POSITIONS
# ==================================================

brush_button = (45, 55)
pen_button = (45, 125)
highlighter_button = (45, 195)
text_button = (45, 265)

font_plus_button = (45, 335)
font_minus_button = (45, 405)

clear_button = (45, 555)
theme_button = (855, 515)


# ==================================================
# 3. COLOUR PALETTE
# ==================================================

palette = [
    ((855, 55), (0, 0, 255)),       # Red
    ((855, 125), (0, 255, 0)),      # Green
    ((855, 195), (255, 0, 0)),     # Blue
    ((855, 265), (0, 255, 255)),   # Yellow
    ((855, 335), (255, 255, 255)), # White
    ((855, 405), (0, 0, 0))        # Black
]


# ==================================================
# 4. TEXT TOOL SETTINGS
# ==================================================

text_input = ""
text_box = None

font_size = 0.7
font_thickness = 2

creating_text_box = False
editing_text = False
resizing_text = False

box_start = None
active_handle = None

MIN_BOX_WIDTH = 40
MIN_BOX_HEIGHT = 30
HANDLE_SIZE = 8
TEXT_PADDING = 7


# ==================================================
# 5. HELPER FUNCTIONS
# ==================================================

def inside_circle(x, y, center, radius):

    cx, cy = center

    return (x - cx) ** 2 + (y - cy) ** 2 <= radius ** 2


def darken_color(color):

    return tuple(int(channel * 0.65) for channel in color)


def inside_canvas(x, y):

    return toolbar_width < x < 810 and 15 < y < 585


def draw_tool_button(canvas, center, label,
                     active=False, hovered=False):

    if active:
        color = (0, 180, 0)
    else:
        color = (90, 90, 90)

    if hovered:
        color = darken_color(color)

    cv.circle(canvas, center, 23, color, -1)
    cv.circle(canvas, center, 23, (220, 220, 220), 2)

    size = cv.getTextSize(
        label,
        cv.FONT_HERSHEY_SIMPLEX,
        0.55,
        2
    )[0]

    tx = center[0] - size[0] // 2
    ty = center[1] + size[1] // 2

    cv.putText(
        canvas,
        label,
        (tx, ty),
        cv.FONT_HERSHEY_SIMPLEX,
        0.55,
        (255, 255, 255),
        2
    )


def draw_color_button(canvas, center, color,
                      selected=False, hovered=False):

    display_color = color

    if hovered:
        display_color = darken_color(color)

    cv.circle(canvas, center, 19, display_color, -1)

    if selected:
        cv.circle(canvas, center, 24, (255, 255, 255), 3)

    elif hovered:
        cv.circle(canvas, center, 22, (255, 255, 255), 2)

    else:
        cv.circle(canvas, center, 21, (150, 150, 150), 1)


# ==================================================
# 6. THEME BUTTON
# ==================================================

def draw_theme_button(canvas, center, hovered=False):

    cx, cy = center

    button_color = (90, 90, 90)

    if hovered:
        button_color = darken_color(button_color)

    cv.circle(canvas, center, 23, button_color, -1)
    cv.circle(canvas, center, 23, (220, 220, 220), 2)

    if dark_mode:

        # Sun icon
        sun_color = (0, 220, 255)

        for angle in range(0, 360, 45):

            rad = np.radians(angle)

            x1 = int(cx + 10 * np.cos(rad))
            y1 = int(cy + 10 * np.sin(rad))

            x2 = int(cx + 15 * np.cos(rad))
            y2 = int(cy + 15 * np.sin(rad))

            cv.line(
                canvas,
                (x1, y1),
                (x2, y2),
                sun_color,
                2
            )

        cv.circle(canvas, center, 7, sun_color, -1)

    else:

        # Moon icon
        moon_color = (255, 230, 180)

        cv.circle(canvas, center, 11, moon_color, -1)

        cv.circle(
            canvas,
            (cx + 6, cy - 5),
            10,
            button_color,
            -1
        )


# ==================================================
# 7. HIGHLIGHTER
# ==================================================

def draw_highlighter(start, end):

    # Darken selected colour while retaining transparency
    highlighter_color = tuple(
        int(channel * 0.65)
        for channel in current_color
    )

    thickness = 16
    radius = thickness // 2

    cv.line(
        highlighter_layer,
        start,
        end,
        highlighter_color,
        thickness,
        cv.LINE_8
    )

    # Rounded ends
    cv.circle(
        highlighter_layer,
        start,
        radius,
        highlighter_color,
        -1
    )

    cv.circle(
        highlighter_layer,
        end,
        radius,
        highlighter_color,
        -1
    )

    # Mask
    cv.line(
        highlighter_mask,
        start,
        end,
        255,
        thickness
    )

    cv.circle(highlighter_mask, start, radius, 255, -1)
    cv.circle(highlighter_mask, end, radius, 255, -1)


# ==================================================
# 8. TEXT MEASUREMENT AND WORD WRAPPING
# ==================================================

def measure_text_width(text):

    return cv.getTextSize(
        text,
        cv.FONT_HERSHEY_SIMPLEX,
        font_size,
        font_thickness
    )[0][0]


def wrap_text(text, max_width):

    lines = []

    # Preserve manually inserted new lines
    paragraphs = text.split("\n")

    for paragraph in paragraphs:

        words = paragraph.split()

        if not words:
            lines.append("")
            continue

        current_line = ""

        for word in words:

            # Handle words wider than the box
            if measure_text_width(word) > max_width:

                if current_line:
                    lines.append(current_line)
                    current_line = ""

                part = ""

                for character in word:

                    test_part = part + character

                    if measure_text_width(test_part) <= max_width:
                        part = test_part

                    else:
                        if part:
                            lines.append(part)

                        part = character

                current_line = part
                continue

            if current_line:
                test_line = current_line + " " + word
            else:
                test_line = word

            if measure_text_width(test_line) <= max_width:
                current_line = test_line

            else:
                lines.append(current_line)
                current_line = word

        if current_line:
            lines.append(current_line)

    return lines


# ==================================================
# 9. TEXT BOX HANDLES
# ==================================================

def get_handles(box):

    x1, y1, x2, y2 = box

    mid_x = (x1 + x2) // 2
    mid_y = (y1 + y2) // 2

    return {
        "tl": (x1, y1),
        "tm": (mid_x, y1),
        "tr": (x2, y1),
        "ml": (x1, mid_y),
        "mr": (x2, mid_y),
        "bl": (x1, y2),
        "bm": (mid_x, y2),
        "br": (x2, y2)
    }


def find_handle(x, y):

    if text_box is None:
        return None

    handles = get_handles(text_box)

    for name, position in handles.items():

        if inside_circle(x, y, position, 10):
            return name

    return None


def update_text_box(x, y):

    global text_box

    if text_box is None:
        return

    x1, y1, x2, y2 = text_box

    # Resize according to the selected handle
    if active_handle in ("tl", "ml", "bl"):
        x1 = min(x, x2 - MIN_BOX_WIDTH)

    if active_handle in ("tr", "mr", "br"):
        x2 = max(x, x1 + MIN_BOX_WIDTH)

    if active_handle in ("tl", "tm", "tr"):
        y1 = min(y, y2 - MIN_BOX_HEIGHT)

    if active_handle in ("bl", "bm", "br"):
        y2 = max(y, y1 + MIN_BOX_HEIGHT)

    # Keep box inside drawing area
    x1 = max(91, x1)
    y1 = max(16, y1)
    x2 = min(809, x2)
    y2 = min(584, y2)

    text_box = (x1, y1, x2, y2)


# ==================================================
# 10. DRAW TEXT
# ==================================================

def render_text(canvas, text, box, color):

    if box is None:
        return

    x1, y1, x2, y2 = box

    available_width = x2 - x1 - 2 * TEXT_PADDING

    lines = wrap_text(text, available_width)

    (_, text_height), baseline = cv.getTextSize(
        "Ag",
        cv.FONT_HERSHEY_SIMPLEX,
        font_size,
        font_thickness
    )

    line_height = text_height + baseline + 4

    current_y = y1 + TEXT_PADDING + text_height

    for line in lines:

        if current_y + baseline > y2 - TEXT_PADDING:
            break

        if line:

            cv.putText(
                canvas,
                line,
                (x1 + TEXT_PADDING, current_y),
                cv.FONT_HERSHEY_SIMPLEX,
                font_size,
                color,
                font_thickness,
                cv.LINE_AA
            )

        current_y += line_height


def commit_text():

    global text_input, text_box, editing_text

    if text_box is not None and text_input.strip():

        # Draw text permanently on the drawing layer
        render_text(img, text_input, text_box, current_color)

        # Draw the same text into the mask
        render_text(
            drawing_mask,
            text_input,
            text_box,
            255
        )

    text_input = ""
    text_box = None
    editing_text = False


def cancel_text():

    global text_input, text_box, editing_text

    text_input = ""
    text_box = None
    editing_text = False


# ==================================================
# 11. TEXT BOX PREVIEW
# ==================================================

def draw_text_box_preview(canvas):

    if text_box is None:
        return

    x1, y1, x2, y2 = text_box

    # Draw rectangular border
    cv.rectangle(
        canvas,
        (x1, y1),
        (x2, y2),
        (0, 180, 255),
        1
    )

    # Draw eight resize handles
    handles = get_handles(text_box)

    for position in handles.values():

        cv.rectangle(
            canvas,
            (
                position[0] - HANDLE_SIZE // 2,
                position[1] - HANDLE_SIZE // 2
            ),
            (
                position[0] + HANDLE_SIZE // 2,
                position[1] + HANDLE_SIZE // 2
            ),
            (255, 255, 255),
            -1
        )

        cv.rectangle(
            canvas,
            (
                position[0] - HANDLE_SIZE // 2,
                position[1] - HANDLE_SIZE // 2
            ),
            (
                position[0] + HANDLE_SIZE // 2,
                position[1] + HANDLE_SIZE // 2
            ),
            (0, 120, 255),
            1
        )


# ==================================================
# 12. CLEAR FUNCTION
# ==================================================

def clear_canvas():

    img[:] = 0
    drawing_mask[:] = 0

    highlighter_layer[:] = 0
    highlighter_mask[:] = 0

    cancel_text()


# ==================================================
# 13. MOUSE CALLBACK
# ==================================================

def draw(event, x, y, flags, param):

    global drawing, mode, current_color
    global previous_x, previous_y
    global mouse_x, mouse_y, dark_mode
    global text_box, text_input
    global editing_text, creating_text_box
    global resizing_text, box_start, active_handle
    global font_size

    mouse_x, mouse_y = x, y

    if event == cv.EVENT_LBUTTONDOWN:

        # ------------------------------------------
        # TOOL BUTTONS
        # ------------------------------------------

        if inside_circle(x, y, brush_button, 23):

            if editing_text:
                commit_text()

            mode = "brush"
            return

        if inside_circle(x, y, pen_button, 23):

            if editing_text:
                commit_text()

            mode = "pen"
            return

        if inside_circle(x, y, highlighter_button, 23):

            if editing_text:
                commit_text()

            mode = "highlighter"
            return

        if inside_circle(x, y, text_button, 23):

            mode = "text"
            return

        if inside_circle(x, y, font_plus_button, 23):

            font_size = min(2.0, round(font_size + 0.1, 1))
            return

        if inside_circle(x, y, font_minus_button, 23):

            font_size = max(0.3, round(font_size - 0.1, 1))
            return

        if inside_circle(x, y, clear_button, 23):

            clear_canvas()
            drawing = False
            return

        if inside_circle(x, y, theme_button, 23):

            dark_mode = not dark_mode
            return

        # ------------------------------------------
        # COLOUR SELECTION
        # ------------------------------------------

        for center, color in palette:

            if inside_circle(x, y, center, 21):

                current_color = color
                return

        # ------------------------------------------
        # TEXT MODE
        # ------------------------------------------

        if mode == "text" and inside_canvas(x, y):

            # Check whether a resize handle was clicked
            if text_box is not None:

                handle = find_handle(x, y)

                if handle is not None:

                    resizing_text = True
                    active_handle = handle
                    editing_text = True
                    return

                # Clicking inside the box allows editing
                x1, y1, x2, y2 = text_box

                if x1 <= x <= x2 and y1 <= y <= y2:

                    editing_text = True
                    return

                # Clicking outside confirms existing text
                if editing_text:
                    commit_text()

            # Create a new box by dragging
            box_start = (x, y)

            text_box = (x, y, x + MIN_BOX_WIDTH, y + MIN_BOX_HEIGHT)

            creating_text_box = True
            editing_text = False
            text_input = ""

            return

        # ------------------------------------------
        # NORMAL DRAWING MODES
        # ------------------------------------------

        if inside_canvas(x, y):

            if editing_text:
                commit_text()

            drawing = True

            previous_x, previous_y = x, y

            if mode == "brush":

                cv.circle(img, (x, y), 10, current_color, -1)
                cv.circle(drawing_mask, (x, y), 10, 255, -1)

            elif mode == "pen":

                cv.circle(img, (x, y), 1, current_color, -1)
                cv.circle(drawing_mask, (x, y), 1, 255, -1)

            elif mode == "highlighter":

                draw_highlighter((x, y), (x, y))

    # ==================================================
    # MOUSE MOVE
    # ==================================================

    elif event == cv.EVENT_MOUSEMOVE:

        # Create box by dragging
        if creating_text_box and box_start is not None:

            sx, sy = box_start

            x1 = min(sx, x)
            y1 = min(sy, y)
            x2 = max(sx, x)
            y2 = max(sy, y)

            text_box = (
                max(91, x1),
                max(16, y1),
                min(809, max(x1 + MIN_BOX_WIDTH, x2)),
                min(584, max(y1 + MIN_BOX_HEIGHT, y2))
            )

        # Resize existing box
        elif resizing_text:

            update_text_box(x, y)

        # Draw with brush, pen or highlighter
        elif drawing and inside_canvas(x, y):

            if mode == "brush":

                cv.circle(img, (x, y), 10, current_color, -1)
                cv.circle(drawing_mask, (x, y), 10, 255, -1)

            elif mode == "pen":

                cv.line(
                    img,
                    (previous_x, previous_y),
                    (x, y),
                    current_color,
                    2
                )

                cv.line(
                    drawing_mask,
                    (previous_x, previous_y),
                    (x, y),
                    255,
                    2
                )

            elif mode == "highlighter":

                draw_highlighter(
                    (previous_x, previous_y),
                    (x, y)
                )

            previous_x, previous_y = x, y

    # ==================================================
    # MOUSE RELEASE
    # ==================================================

    elif event == cv.EVENT_LBUTTONUP:

        drawing = False

        if creating_text_box:

            creating_text_box = False
            editing_text = True
            box_start = None

        if resizing_text:

            resizing_text = False
            active_handle = None

        previous_x, previous_y = -1, -1


# ==================================================
# 14. CREATE WINDOW
# ==================================================

cv.namedWindow("Paint", cv.WINDOW_AUTOSIZE)
cv.setMouseCallback("Paint", draw)


# ==================================================
# 15. MAIN APPLICATION LOOP
# ==================================================

while True:

    # Theme
    if dark_mode:

        background_color = (30, 30, 30)
        toolbar_color = (15, 15, 15)

    else:

        background_color = (245, 245, 245)
        toolbar_color = (215, 215, 215)

    # Create background
    display = np.full(
        (HEIGHT, WIDTH, 3),
        background_color,
        dtype=np.uint8
    )

    # Add brush, pen and committed text
    drawing_pixels = drawing_mask > 0
    display[drawing_pixels] = img[drawing_pixels]

    # Add transparent highlighter strokes
    blended = cv.addWeighted(
        display,
        0.55,
        highlighter_layer,
        0.45,
        0
    )

    highlighter_pixels = highlighter_mask > 0
    display[highlighter_pixels] = blended[highlighter_pixels]

    # Text preview
    if editing_text and text_box is not None:

        render_text(
            display,
            text_input,
            text_box,
            current_color
        )

        draw_text_box_preview(display)

    # Draw toolbars
    cv.rectangle(
        display,
        (0, 0),
        (90, 600),
        toolbar_color,
        -1
    )

    cv.rectangle(
        display,
        (810, 0),
        (900, 600),
        toolbar_color,
        -1
    )

    # ------------------------------------------
    # LEFT TOOLBAR
    # ------------------------------------------

    draw_tool_button(
        display,
        brush_button,
        "B",
        mode == "brush",
        inside_circle(mouse_x, mouse_y, brush_button, 23)
    )

    draw_tool_button(
        display,
        pen_button,
        "P",
        mode == "pen",
        inside_circle(mouse_x, mouse_y, pen_button, 23)
    )

    draw_tool_button(
        display,
        highlighter_button,
        "H",
        mode == "highlighter",
        inside_circle(mouse_x, mouse_y, highlighter_button, 23)
    )

    draw_tool_button(
        display,
        text_button,
        "T",
        mode == "text",
        inside_circle(mouse_x, mouse_y, text_button, 23)
    )

    draw_tool_button(
        display,
        font_plus_button,
        "A+",
        False,
        inside_circle(mouse_x, mouse_y, font_plus_button, 23)
    )

    draw_tool_button(
        display,
        font_minus_button,
        "A-",
        False,
        inside_circle(mouse_x, mouse_y, font_minus_button, 23)
    )

    draw_tool_button(
        display,
        clear_button,
        "C",
        False,
        inside_circle(mouse_x, mouse_y, clear_button, 23)
    )

    # ------------------------------------------
    # RIGHT TOOLBAR
    # ------------------------------------------

    for center, color in palette:

        draw_color_button(
            display,
            center,
            color,
            current_color == color,
            inside_circle(mouse_x, mouse_y, center, 21)
        )

    draw_theme_button(
        display,
        theme_button,
        inside_circle(mouse_x, mouse_y, theme_button, 23)
    )

    # ------------------------------------------
    # FONT SIZE INDICATOR
    # ------------------------------------------

    cv.putText(
        display,
        str(font_size),
        (25, 460),
        cv.FONT_HERSHEY_SIMPLEX,
        0.45,
        (220, 220, 220),
        1
    )

    # Show application
    cv.imshow("Paint", display)

    # ------------------------------------------
    # KEYBOARD INPUT
    # ------------------------------------------

    key = cv.waitKey(1) & 0xFF

    if editing_text:

        # Enter = new line
        if key == 13:

            text_input += "\n"

        # Backspace = remove character
        elif key in (8, 127):

            text_input = text_input[:-1]

        # Escape = cancel current text
        elif key == 27:

            cancel_text()

        # Space
        elif key == 32:

            text_input += " "

        # Printable English characters
        elif 33 <= key <= 126:

            text_input += chr(key)

    else:

        # C = clear
        if key == ord("c"):

            clear_canvas()

        # Escape = exit
        elif key == 27:

            break


# ==================================================
# 16. CLOSE APPLICATION
# ==================================================

cv.destroyAllWindows()
