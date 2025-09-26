# import  cv2
#
# print(cv2.getVersionString())
#
# image = cv2.imread("opencv.jpg")#读取数据类型
# print(image.shape)
#
# cv2.imshow("image",image)#显示图片的数据在窗口
# cv2.waitKey()#控制窗口暂停


# import cv2
#
# # 加载人脸检测分类器
# face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
# # 打开摄像头
# capture = cv2.VideoCapture(0)
# while True:
#     # 读取一帧图像
#     ret, frame = capture.read()
#     # 如果读取失败，退出循环
#     if not ret:
#         break
#     # 转换为灰度图像，提高检测效率
#     gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
#     # 检测人脸
#     faces = face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(30, 30))
#     # 在检测到的人脸周围绘制矩形框
#     for (x, y, w, h) in faces:
#         cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
#         cv2.putText(frame, 'person', (x, y - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 0), 2)
#     # 显示结果
#     cv2.imshow("Face Detection", frame)
#     # 按下任意键退出
#     key = cv2.waitKey(1)
#     if key != -1:
#         break
#
# # 释放资源
# capture.release()
# cv2.destroyAllWindows()


import cv2
import serial
import time

# 配置参数 - 用户需根据实际硬件修改
SERIAL_PORT = 'COM3'  # 串口号，Windows通常为COMx，Linux/macOS为/dev/ttyUSBx
BAUD_RATE = 9600  # 波特率，需与电机控制器一致
CAMERA_INDEX = 0  # 摄像头索引，通常为0
TARGET_COLOR = (0, 255, 0)  # 目标颜色（BGR格式），此处为绿色
MIN_AREA = 500  # 最小检测面积，过滤小物体


def init_serial(port, baudrate):
    """初始化串口通信"""
    try:
        ser = serial.Serial(port, baudrate, timeout=1)
        time.sleep(2)  # 等待串口初始化完成
        print(f"串口已连接：{port}")
        return ser
    except Exception as e:
        print(f"串口连接失败：{e}")
        return None


def init_camera(index):
    """初始化摄像头"""
    cap = cv2.VideoCapture(index)
    if not cap.isOpened():
        print("无法打开摄像头")
        return None
    # 设置摄像头分辨率（根据需要调整）
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    return cap


def detect_target(frame):
    """检测目标物体并返回中心坐标"""
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

    # 定义目标颜色的HSV范围（此处为绿色范围示例，需根据实际情况调整）
    lower = cv2.inRange(hsv, (40, 40, 40), (70, 255, 255))
    mask = cv2.inRange(hsv, (40, 40, 40), (70, 255, 255))

    # 寻找轮廓
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    if contours:
        # 找到最大轮廓
        max_contour = max(contours, key=cv2.contourArea)
        area = cv2.contourArea(max_contour)

        if area > MIN_AREA:
            # 计算轮廓中心
            M = cv2.moments(max_contour)
            if M["m00"] != 0:
                cx = int(M["m10"] / M["m00"])
                cy = int(M["m01"] / M["m00"])
                # 在图像上绘制中心点
                cv2.circle(frame, (cx, cy), 5, (0, 0, 255), -1)
                return (cx, cy, frame)

    return (None, None, frame)


def generate_motor_command(x_pos, frame_width=640):
    """根据目标x坐标生成电机控制指令"""
    # 简单比例控制示例，将x坐标转换为电机转动方向和步数
    center_x = frame_width // 2
    error = x_pos - center_x

    # 根据误差生成指令（此处为示例，需根据电机控制器协议修改）
    if abs(error) < 20:  # 允许的误差范围
        return "STOP\n"  # 停止指令
    elif error > 0:
        return "RIGHT,5\n"  # 向右转动5步
    else:
        return "LEFT,5\n"  # 向左转动5步


def main():
    # 初始化
    ser = init_serial(SERIAL_PORT, BAUD_RATE)
    cap = init_camera(CAMERA_INDEX)

    if not ser or not cap:
        print("初始化失败，程序退出")
        return

    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                print("无法获取图像")
                break

            # 检测目标
            cx, cy, frame = detect_target(frame)

            # 显示图像
            cv2.imshow("Camera Feed", frame)

            # 生成并发送电机指令
            if cx is not None:
                command = generate_motor_command(cx)
                ser.write(command.encode('utf-8'))
                print(f"发送指令: {command.strip()}")

            # 按'q'退出
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break

            time.sleep(0.1)  # 控制循环频率

    finally:
        # 释放资源
        if cap:
            cap.release()
        if ser:
            ser.close()
        cv2.destroyAllWindows()
        print("程序已退出，资源已释放")


if __name__ == "__main__":
    main()