import cv2

cap=cv2.VideoCapture(0)

while True:
    ret,frame=cap.read()

    if not ret:
        print("Camera not Working")
        break

    cv2.imshow("Camera_test",frame)

    if cv2.waitKey(1) ==27:
        break

cap.release()
cv2.destroyAllWindows()
