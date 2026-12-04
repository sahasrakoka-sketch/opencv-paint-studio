
import cv2 as cv
import numpy as np

# Create canvas
img = np.zeros((600, 900, 3), dtype=np.uint8)

# Separate highlighter layers
highlighter_layer = np.zeros_like(img)
highlighter_mask = np.zeros((600, 900), dtype=np.uint8)

# Drawing settings
drawing = False
mode = "brush"
current_color = (255, 255, 255)

previous_x, previous_y = -1, -1
mouse_x, mouse_y = -1, -1

# Toolbar dimensions
toolbar_width = 90

# Tool button positions
brush_button = (45, 55)
pen_button = (45, 125)
highlighter_button = (45, 195)
clear_button = (45, 555)

# Colour palette (BGR)
palette = [
    ((855, 55), (0, 0, 255)),       # Red
    ((855, 125), (0, 255, 0)),      # Green
    ((855, 195), (255, 0, 0)),     # Blue
    ((855, 265), (0, 255, 255)),   # Yellow
    ((855, 335), (255, 255, 255)), # White
    ((855, 405), (0, 0, 0))        # Black
]


# Check whether mouse is inside a circle
def inside_circle(x, y, center, radius):
    cx, cy = center
    return (x - cx) ** 2 + (y - cy) ** 2 <= radius ** 2


# Darken colour for hover effect
def darken_color(color):
    return tuple(int(channel * 0.65) for channel in color)


# Draw tool buttons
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


# Draw colour buttons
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


# Draw highlighter stroke on separate layer
def draw_highlighter(start, end):

    cv.line(
        highlighter_layer,
        start,
        end,
        current_color,
        20
    )

    cv.line(
        highlighter_mask,
        start,
        end,
        255,
        20
    )


# Clear canvas and highlighter layers
def clear_canvas():
    img[:] = 0
    highlighter_layer[:] = 0
    highlighter_mask[:] = 0


# Mouse callback
def draw(event, x, y, flags, param):

    global drawing, mode, current_color
    global previous_x, previous_y
    global mouse_x, mouse_y

    mouse_x, mouse_y = x, y

    if event == cv.EVENT_LBUTTONDOWN:

        # Brush button
        if inside_circle(x, y, brush_button, 23):
            mode = "brush"
            drawing = False
            return

        # Pen button
        if inside_circle(x, y, pen_button, 23):
            mode = "pen"
            drawing = False
            return

        # Highlighter button
        if inside_circle(x, y, highlighter_button, 23):
            mode = "highlighter"
            drawing = False
            return

        # Clear button
        if inside_circle(x, y, clear_button, 23):
            clear_canvas()
            drawing = False
            return

        # Select colour
        for center, color in palette:
            if inside_circle(x, y, center, 21):
                current_color = color
                drawing = False
                return

        # Start drawing inside canvas
        if toolbar_width < x < 810 and 15 < y < 585:

            drawing = True
            previous_x, previous_y = x, y

            if mode == "brush":
                cv.circle(img, (x, y), 10, current_color, -1)

            elif mode == "pen":
                cv.circle(img, (x, y), 1, current_color, -1)

            elif mode == "highlighter":
                draw_highlighter((x, y), (x, y))

    elif event == cv.EVENT_MOUSEMOVE:

        if drawing:

            if toolbar_width < x < 810 and 15 < y < 585:

                if mode == "brush":
                    cv.circle(img, (x, y), 10, current_color, -1)

                elif mode == "pen":
                    cv.line(
                        img,
                        (previous_x, previous_y),
                        (x, y),
                        current_color,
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


# Create OpenCV window
cv.namedWindow("Paint", cv.WINDOW_AUTOSIZE)
cv.setMouseCallback("Paint", draw)


# Main application loop
while True:

    # Original canvas
    display = img.copy()

    # Blend highlighter layer with original canvas
    blended = cv.addWeighted(
        img, 0.7,
        highlighter_layer, 0.3,
        0
    )

    # Apply blend only where highlighter was used
    mask_pixels = highlighter_mask > 0
    display[mask_pixels] = blended[mask_pixels]

    # Left toolbar background
    cv.rectangle(
        display, (0, 0), (90, 600),
        (35, 35, 35), -1
    )

    # Right colour toolbar background
    cv.rectangle(
        display, (810, 0), (900, 600),
        (35, 35, 35), -1
    )

    # Draw top-left tools
    draw_tool_button(
        display, brush_button, "B",
        mode == "brush",
        inside_circle(mouse_x, mouse_y, brush_button, 23)
    )

    draw_tool_button(
        display, pen_button, "P",
        mode == "pen",
        inside_circle(mouse_x, mouse_y, pen_button, 23)
    )

    draw_tool_button(
        display, highlighter_button, "H",
        mode == "highlighter",
        inside_circle(mouse_x, mouse_y, highlighter_button, 23)
    )

    # Draw bottom-left Clear button
    draw_tool_button(
        display, clear_button, "C",
        False,
        inside_circle(mouse_x, mouse_y, clear_button, 23)
    )

    # Draw right-side colour palette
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

    # Display application
    cv.imshow("Paint", display)

    key = cv.waitKey(1) & 0xFF

    if key == ord('c'):
        clear_canvas()

    elif key == 27:
        break


cv.destroyAllWindows()
