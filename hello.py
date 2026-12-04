
import cv2 as cv
import numpy as np

# Create canvas
img = np.zeros((500, 700, 3), dtype=np.uint8)

# Drawing settings
drawing = False
mode = "brush"
previous_x, previous_y = -1, -1

# Button positions
brush_button = (20, 20, 130, 65)
pen_button = (150, 20, 260, 65)


def draw_button(canvas, text, position, active=False):
    x1, y1, x2, y2 = position

    color = (0, 150, 0) if active else (100, 100, 100)

    cv.rectangle(canvas, (x1, y1), (x2, y2), color, -1)
    cv.putText(
        canvas, text, (x1 + 15, y1 + 30),
        cv.FONT_HERSHEY_SIMPLEX, 0.7,
        (255, 255, 255), 2
    )


def draw(event, x, y, flags, param):
    global drawing, mode, previous_x, previous_y

    if event == cv.EVENT_LBUTTONDOWN:

        # Check if Brush button was clicked
        if 20 <= x <= 130 and 20 <= y <= 65:
            mode = "brush"
            drawing = False
            return

        # Check if Pen button was clicked
        if 150 <= x <= 260 and 20 <= y <= 65:
            mode = "pen"
            drawing = False
            return

        # Start drawing only below the buttons
        if y > 80:
            drawing = True
            previous_x, previous_y = x, y

            if mode == "brush":
                cv.circle(img, (x, y), 10, (255, 255, 255), -1)

    elif event == cv.EVENT_MOUSEMOVE:

        if drawing:
            if mode == "brush":
                cv.circle(img, (x, y), 10, (255, 255, 255), -1)

            elif mode == "pen":
                cv.line(
                    img,
                    (previous_x, previous_y),
                    (x, y),
                    (255, 255, 255),
                    2
                )

            previous_x, previous_y = x, y

    elif event == cv.EVENT_LBUTTONUP:
        drawing = False
        previous_x, previous_y = -1, -1


cv.namedWindow("Paint", cv.WINDOW_NORMAL)
cv.setMouseCallback("Paint", draw)

while True:

    # Create a fresh display copy
    display = img.copy()

    # Draw buttons
    draw_button(display, "BRUSH", brush_button, mode == "brush")
    draw_button(display, "PEN", pen_button, mode == "pen")

    cv.imshow("Paint", display)

    key = cv.waitKey(1) & 0xFF

    if key == ord('c'):
        img[:] = 0

    elif key == 27:
        break

cv.destroyAllWindows()
