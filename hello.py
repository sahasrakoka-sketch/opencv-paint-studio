import cv2 as cv
import numpy as np

# Create a blank image
img = np.zeros((500, 700, 3), dtype=np.uint8)

drawing = False

def draw(event, x, y, flags, param):
    global drawing

    if event == cv.EVENT_LBUTTONDOWN:
        drawing = True

    elif event == cv.EVENT_MOUSEMOVE:
        if drawing:
            cv.circle(img, (x, y), 5, (255, 255, 255), -1)

    elif event == cv.EVENT_LBUTTONUP:
        drawing = False


cv.namedWindow("Paint")
cv.setMouseCallback("Paint", draw)

while True:
    cv.imshow("Paint", img)

    if cv.waitKey(1) & 0xFF == 27:
        break

cv.destroyAllWindows()