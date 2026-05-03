# import cv2
# import numpy as np

# print("Starting Color Calibration Tool...")
# print("Instructions:")
# print("1. Draw a rectangle around the BLUE part of your cloth")
# print("2. Press SPACE to capture the HSV range")
# print("3. Press 'q' to quit")

# cap = cv2.VideoCapture(0)

# # Mouse event variables
# drawing = False
# start_x, start_y = 0, 0
# selected_region = None

# def mouse_callback(event, x, y, flags, param):
#     global drawing, start_x, start_y, selected_region
    
#     if event == cv2.EVENT_LBUTTONDOWN:
#         drawing = True
#         start_x, start_y = x, y
    
#     elif event == cv2.EVENT_MOUSEMOVE:
#         if drawing:
#             selected_region = (start_x, start_y, x, y)
    
#     elif event == cv2.EVENT_LBUTTONUP:
#         drawing = False
#         selected_region = (start_x, start_y, x, y)

# cv2.namedWindow("Color Calibration")
# cv2.setMouseCallback("Color Calibration", mouse_callback)

# while True:
#     ret, frame = cap.read()
    
#     if not ret:
#         break
    
#     frame = np.flip(frame, axis=1)
#     display_frame = frame.copy()
    
#     # Draw rectangle if selection exists
#     if selected_region is not None:
#         x1, y1, x2, y2 = selected_region
#         cv2.rectangle(display_frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
#         cv2.putText(display_frame, "Press SPACE to capture HSV range", (10, 30), 
#                     cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
#     else:
#         cv2.putText(display_frame, "Draw a rectangle around BLUE cloth", (10, 30), 
#                     cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
    
#     cv2.putText(display_frame, "Press 'q' to quit", (10, 70), 
#                 cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
    
#     cv2.imshow("Color Calibration", display_frame)
    
#     key = cv2.waitKey(1)
    
#     if key == ord('q'):
#         break
    
#     elif key == ord(' ') and selected_region is not None:
#         # Extract the selected region
#         x1, y1, x2, y2 = selected_region
#         x1, x2 = min(x1, x2), max(x1, x2)
#         y1, y2 = min(y1, y2), max(y1, y2)
        
#         roi = frame[y1:y2, x1:x2]
        
#         if roi.size > 0:
#             # Convert to HSV
#             hsv_roi = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
            
#             # Calculate min and max for each channel
#             h_min, s_min, v_min = hsv_roi[:, :, 0].min(), hsv_roi[:, :, 1].min(), hsv_roi[:, :, 2].min()
#             h_max, s_max, v_max = hsv_roi[:, :, 0].max(), hsv_roi[:, :, 1].max(), hsv_roi[:, :, 2].max()
            
#             # Add some margin for better detection
#             h_min = max(0, h_min - 5)
#             s_min = max(0, s_min - 20)
#             v_min = max(0, v_min - 20)
            
#             h_max = min(180, h_max + 5)
#             s_max = min(255, s_max + 20)
#             v_max = min(255, v_max + 20)
            
#             print("\n" + "="*50)
#             print("CALIBRATION RESULTS:")
#             print("="*50)
#             print(f"Lower Blue Range: np.array([{h_min}, {s_min}, {v_min}])")
#             print(f"Upper Blue Range: np.array([{h_max}, {s_max}, {v_max}])")
#             print("="*50)
#             print("\nCopy these values to invisible_cloak.py:")
#             print(f"lower_blue = np.array([{h_min}, {s_min}, {v_min}])")
#             print(f"upper_blue = np.array([{h_max}, {s_max}, {v_max}])")
#             print("="*50 + "\n")

# cap.release()
# cv2.destroyAllWindows()
import cv2
import numpy as np

print("=" * 55)
print("  Color Calibration Tool for Invisible Cloak")
print("=" * 55)
print("Instructions:")
print("  1. Draw a rectangle over your cloth colour")
print("  2. Press SPACE to capture HSV range")
print("  3. Press 'r' to reset selection")
print("  4. Press 'q' to quit")
print("=" * 55)

cap = cv2.VideoCapture(0)
cap.set(cv2.CAP_PROP_FRAME_WIDTH,  640)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

drawing       = False
start_x = start_y = 0
selected_region = None

def mouse_callback(event, x, y, flags, param):
    global drawing, start_x, start_y, selected_region
    if event == cv2.EVENT_LBUTTONDOWN:
        drawing, start_x, start_y = True, x, y
    elif event == cv2.EVENT_MOUSEMOVE and drawing:
        selected_region = (start_x, start_y, x, y)
    elif event == cv2.EVENT_LBUTTONUP:
        drawing = False
        selected_region = (start_x, start_y, x, y)

cv2.namedWindow("Color Calibration")
cv2.setMouseCallback("Color Calibration", mouse_callback)

while True:
    ret, frame = cap.read()
    if not ret:
        break

    frame   = cv2.flip(frame, 1)
    display = frame.copy()

    # Show live HSV of centre pixel for guidance
    h, w    = frame.shape[:2]
    cx, cy  = w // 2, h // 2
    hsv_c   = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    h_val, s_val, v_val = hsv_c[cy, cx]
    cv2.putText(display, f"Centre HSV: [{h_val}, {s_val}, {v_val}]",
                (10, display.shape[0] - 10),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)

    if selected_region is not None:
        x1, y1, x2, y2 = selected_region
        cv2.rectangle(display, (x1, y1), (x2, y2), (0, 255, 0), 2)
        cv2.putText(display, "Press SPACE to capture",
                    (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
    else:
        cv2.putText(display, "Draw a rectangle over your cloth",
                    (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)

    cv2.putText(display, "Press 'q' to quit | 'r' to reset",
                (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 1)

    cv2.imshow("Color Calibration", display)
    key = cv2.waitKey(1) & 0xFF

    if key == ord('q'):
        break

    elif key == ord('r'):
        selected_region = None

    elif key == ord(' ') and selected_region is not None:
        x1, y1, x2, y2 = selected_region
        x1, x2 = sorted([x1, x2])
        y1, y2 = sorted([y1, y2])

        roi = frame[y1:y2, x1:x2]
        if roi.size == 0:
            print("Selection too small — try again.")
            continue

        hsv_roi = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)

        # Use percentiles instead of min/max to ignore outlier pixels
        h_min = max(0,   int(np.percentile(hsv_roi[:,:,0],  5)) - 8)
        s_min = max(0,   int(np.percentile(hsv_roi[:,:,1],  5)) - 30)
        v_min = max(0,   int(np.percentile(hsv_roi[:,:,2],  5)) - 30)
        h_max = min(180, int(np.percentile(hsv_roi[:,:,0], 95)) + 8)
        s_max = min(255, int(np.percentile(hsv_roi[:,:,1], 95)) + 30)
        v_max = min(255, int(np.percentile(hsv_roi[:,:,2], 95)) + 30)

        print("\n" + "=" * 55)
        print("  CALIBRATION RESULTS")
        print("=" * 55)
        print(f"  lower_blue = np.array([{h_min}, {s_min}, {v_min}])")
        print(f"  upper_blue = np.array([{h_max}, {s_max}, {v_max}])")
        print("=" * 55)
        print("  Copy these two lines into invisible_cloak.py")
        print("=" * 55 + "\n")

cap.release()
cv2.destroyAllWindows()