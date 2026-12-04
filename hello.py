
import cv2 as cv
import numpy as np

# Create canvas
img = np.zeros((500, 700, 3), dtype=np.uint8)

drawing = False
mode = "brush"
current_color = (255, 255, 255)

previous_x, previous_y = -1, -1

# Square tool buttons: x1, y1, x2, y2
brush_button = (15, 15, 60, 60)
pen_button = (70, 15, 115, 60)

# Colour palette: position and BGR colour
palette = [
    ((140, 20, 170, 50), (0, 0, 255)),       # Red
    ((180, 20, 210, 50), (0, 255, 0)),       # Green
    ((220, 20, 250, 50), (255, 0, 0)),       # Blue
    ((260, 20, 290, 50), (0, 255, 255)),    # Yellow
    ((300, 20, 330, 50), (255, 255, 255))   # White
]


def inside(x, y, button):
    x1, y1, x2, y2 = button
    return x1 <= x <= x2 and y1 <= y <= y2


def draw_button(canvas, text, position, active=False):
    x1, y1, x2, y2 = position

    color = (0, 150, 0) if active else (100, 100, 100)

    cv.rectangle(canvas, (x1, y1), (x2, y2), color, -1)

    cv.putText(
        canvas,
        text,
        (x1 + 12, y1 + 32),
        cv.FONT_HERSHEY_SIMPLEX,
        0.7,
        (255, 255, 255),
        2
    )


def draw(event, x, y, flags, param):
    global drawing, mode, current_color
    global previous_x, previous_y

    if event == cv.EVENT_LBUTTONDOWN:

        # Check Brush button
        if inside(x, y, brush_button):
            mode = "brush"
            drawing = False
            return

        # Check Pen button
        if inside(x, y, pen_button):
            mode = "pen"
            drawing = False
            return

        # Check colour selection
        for position, color in palette:
            if inside(x, y, position):
                current_color = color
                drawing = False
                return

        # Start drawing below the toolbar
        if y > 75:
            drawing = True
            previous_x, previous_y = x, y

            if mode == "brush":
                cv.circle(img, (x, y), 10, current_color, -1)

            elif mode == "pen":
                cv.circle(img, (x, y), 1, current_color, -1)

    elif event == cv.EVENT_MOUSEMOVE:

        if drawing:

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

            previous_x, previous_y = x, y

    elif event == cv.EVENT_LBUTTONUP:
        drawing = False
        previous_x, previous_y = -1, -1


cv.namedWindow("Paint", cv.WINDOW_NORMAL)
cv.setMouseCallback("Paint", draw)

while True:

    display = img.copy()

    # Draw square tool buttons
    draw_button(display, "B", brush_button, mode == "brush")
    draw_button(display, "P", pen_button, mode == "pen")

    # Draw colour selection squares
    for position, color in palette:
        x1, y1, x2, y2 = position

        cv.rectangle(display, (x1, y1), (x2, y2), color, -1)

        # Highlight selected colour
        if current_color == color:
            cv.rectangle(
                display,
                (x1 - 2, y1 - 2),
                (x2 + 2, y2 + 2),
                (200, 200, 200),
                2
            )

    cv.imshow("Paint", display)

    key = cv.waitKey(1) & 0xFF

    if key == ord('c'):
        img[:] = 0

    elif key == 27:
        break

cv.destroyAllWindows()
