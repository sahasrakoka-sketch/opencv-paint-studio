
import cv2 as cv
import numpy as np

# ==========================================
# 1. CREATE CANVAS
# ==========================================

HEIGHT, WIDTH = 600, 900

# Drawing layer
img = np.zeros((HEIGHT, WIDTH, 3), dtype=np.uint8)
drawing_mask = np.zeros((HEIGHT, WIDTH), dtype=np.uint8)

# Highlighter layers
highlighter_layer = np.zeros_like(img)
highlighter_mask = np.zeros((HEIGHT, WIDTH), dtype=np.uint8)

drawing = False
mode = "brush"
current_color = (255, 255, 255)

# Start in dark mode
dark_mode = True

previous_x, previous_y = -1, -1
mouse_x, mouse_y = -1, -1

toolbar_width = 90


# ==========================================
# 2. BUTTON POSITIONS
# ==========================================

brush_button = (45, 55)
pen_button = (45, 125)
highlighter_button = (45, 195)
clear_button = (45, 555)

# Theme toggle button on right toolbar
theme_button = (855, 515)

# Colour palette (BGR format)
palette = [
    ((855, 55), (0, 0, 255)),       # Red
    ((855, 125), (0, 255, 0)),      # Green
    ((855, 195), (255, 0, 0)),      # Blue
    ((855, 265), (0, 255, 255)),   # Yellow
    ((855, 335), (255, 255, 255)), # White
    ((855, 405), (0, 0, 0))        # Black
]


# ==========================================
# 3. HELPER FUNCTIONS
# ==========================================

def inside_circle(x, y, center, radius):

    cx, cy = center

    return (x - cx) ** 2 + (y - cy) ** 2 <= radius ** 2


def darken_color(color):

    return tuple(int(channel * 0.65) for channel in color)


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

    text_size = cv.getTextSize(
        label, cv.FONT_HERSHEY_SIMPLEX, 0.6, 2
    )[0]

    text_x = center[0] - text_size[0] // 2
    text_y = center[1] + text_size[1] // 2

    cv.putText(
        canvas, label, (text_x, text_y),
        cv.FONT_HERSHEY_SIMPLEX, 0.6,
        (255, 255, 255), 2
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


# ==========================================
# 4. THEME TOGGLE BUTTON
# ==========================================

def draw_theme_button(canvas, center, hovered=False):

    cx, cy = center

    # Circular button
    button_color = (90, 90, 90)

    if hovered:
        button_color = darken_color(button_color)

    cv.circle(canvas, center, 23, button_color, -1)
    cv.circle(canvas, center, 23, (220, 220, 220), 2)

    if dark_mode:

        # SUN ICON: click to switch to light mode

        sun_color = (0, 220, 255)

        # Sun rays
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

        # MOON ICON: click to switch to dark mode

        moon_color = (255, 230, 180)

        cv.circle(canvas, center, 11, moon_color, -1)

        # Cover part of the moon to create a crescent
        cover_color = (245, 245, 245)

        cv.circle(
            canvas,
            (cx + 6, cy - 5),
            10,
            cover_color,
            -1
        )


# ==========================================
# 5. HIGHLIGHTER FUNCTION
# ==========================================

def draw_highlighter(start, end):

    cv.line(
        highlighter_layer,
        start,
        end,
        current_color,
        16,
        cv.LINE_8
    )

    cv.circle(highlighter_layer, start, 8, current_color, -1)
    cv.circle(highlighter_layer, end, 8, current_color, -1)

    cv.line(highlighter_mask, start, end, 255, 16)

    cv.circle(highlighter_mask, start, 8, 255, -1)
    cv.circle(highlighter_mask, end, 8, 255, -1)


# ==========================================
# 6. CLEAR FUNCTION
# ==========================================

def clear_canvas():

    img[:] = 0
    drawing_mask[:] = 0

    highlighter_layer[:] = 0
    highlighter_mask[:] = 0


# ==========================================
# 7. MOUSE CALLBACK
# ==========================================

def draw(event, x, y, flags, param):

    global drawing, mode, current_color
    global previous_x, previous_y
    global mouse_x, mouse_y, dark_mode

    mouse_x, mouse_y = x, y

    if event == cv.EVENT_LBUTTONDOWN:

        # Brush
        if inside_circle(x, y, brush_button, 23):

            mode = "brush"
            drawing = False
            return

        # Pen
        if inside_circle(x, y, pen_button, 23):

            mode = "pen"
            drawing = False
            return

        # Highlighter
        if inside_circle(x, y, highlighter_button, 23):

            mode = "highlighter"
            drawing = False
            return

        # Clear
        if inside_circle(x, y, clear_button, 23):

            clear_canvas()
            drawing = False
            return

        # Theme toggle
        if inside_circle(x, y, theme_button, 23):

            dark_mode = not dark_mode
            drawing = False
            return

        # Colour selection
        for center, color in palette:

            if inside_circle(x, y, center, 21):

                current_color = color
                drawing = False
                return

        # Start drawing
        if toolbar_width < x < 810 and 15 < y < 585:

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

    elif event == cv.EVENT_MOUSEMOVE:

        if drawing:

            if toolbar_width < x < 810 and 15 < y < 585:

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

    elif event == cv.EVENT_LBUTTONUP:

        drawing = False
        previous_x, previous_y = -1, -1


# ==========================================
# 8. CREATE WINDOW
# ==========================================

cv.namedWindow("Paint", cv.WINDOW_AUTOSIZE)
cv.setMouseCallback("Paint", draw)


# ==========================================
# 9. MAIN APPLICATION LOOP
# ==========================================

while True:

    # Choose background based on theme
    if dark_mode:
        background_color = (30, 30, 30)
        toolbar_color = (15, 15, 15)
    else:
        background_color = (245, 245, 245)
        toolbar_color = (215, 215, 215)

    # Create canvas with selected background
    display = np.full(
        (HEIGHT, WIDTH, 3),
        background_color,
        dtype=np.uint8
    )

    # Add brush and pen drawings
    mask_pixels = drawing_mask > 0
    display[mask_pixels] = img[mask_pixels]

    # Blend highlighter
    blended = cv.addWeighted(
        display,
        0.55,
        highlighter_layer,
        0.45,
        0
    )

    highlighter_pixels = highlighter_mask > 0
    display[highlighter_pixels] = blended[highlighter_pixels]

    # Left toolbar
    cv.rectangle(
        display,
        (0, 0),
        (90, 600),
        toolbar_color,
        -1
    )

    # Right toolbar
    cv.rectangle(
        display,
        (810, 0),
        (900, 600),
        toolbar_color,
        -1
    )

    # Brush button
    draw_tool_button(
        display,
        brush_button,
        "B",
        mode == "brush",
        inside_circle(mouse_x, mouse_y, brush_button, 23)
    )

    # Pen button
    draw_tool_button(
        display,
        pen_button,
        "P",
        mode == "pen",
        inside_circle(mouse_x, mouse_y, pen_button, 23)
    )

    # Highlighter button
    draw_tool_button(
        display,
        highlighter_button,
        "H",
        mode == "highlighter",
        inside_circle(mouse_x, mouse_y, highlighter_button, 23)
    )

    # Clear button
    draw_tool_button(
        display,
        clear_button,
        "C",
        False,
        inside_circle(mouse_x, mouse_y, clear_button, 23)
    )

    # Colour palette
    for center, color in palette:

        color_hover = inside_circle(
            mouse_x, mouse_y, center, 21
        )

        draw_color_button(
            display,
            center,
            color,
            current_color == color,
            color_hover
        )

    # Theme toggle button
    draw_theme_button(
        display,
        theme_button,
        inside_circle(mouse_x, mouse_y, theme_button, 23)
    )

    # Display
    cv.imshow("Paint", display)

    # Keyboard controls
    key = cv.waitKey(1) & 0xFF

    if key == ord('c'):

        clear_canvas()

    elif key == 27:

        break


# Close application
cv.destroyAllWindows()
