import cv2
import os

def extract_frames(video_path, output_folder):
    # ساخت پوشه خروجی اگه وجود نداشت
    if not os.path.exists(output_folder):
        os.makedirs(output_folder)

    print(f"در حال باز کردن ویدیو: {video_path}")
    cap = cv2.VideoCapture(video_path)
    
    if not cap.isOpened():
        print("خطا: ویدیو پیدا نشد! مطمئن شو مسیر درسته.")
        return

    frame_count = 0
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        
        frame_count += 1
        # اسم عکس‌ها به صورت frame_0001.jpg تا آخر ذخیره میشه
        frame_name = f"frame_{frame_count:04d}.jpg"
        frame_path = os.path.join(output_folder, frame_name)
        
        cv2.imwrite(frame_path, frame)
        print(f"ذخیره شد: {frame_name}", end="\r")

    cap.release()
    print(f"\nپایان! تعداد کل فریم‌های استخراج شده: {frame_count} عدد.")
    print("این عدد رو تو فایل main.html برای متغیر frameCount تنظیم کن.")

if __name__ == "__main__":
    # آدرس فایل ویدیوی شما و پوشه خروجی عکس‌ها
    video_file = "static/video.mp4"
    output_dir = "static/frames"
    
    extract_frames(video_file, output_dir)