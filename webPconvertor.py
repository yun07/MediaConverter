import os
import sys
import shutil
import subprocess

# ==============================================================================
# ⚙️ 程式預設配置區 (CONFIG) - 可根據需求自由修改
# ==============================================================================
DEFAULT_QUALITY = 50          # 預設品質 (1 - 100)
DEFAULT_WIDTH = 0             # 預設寬度 (0 代表跟隨來源 Source Resolution)
DEFAULT_FPS = 15              # 預設影格率 (推薦 12-20)
DEFAULT_PRESET = "default"    # 預設情境 (default, picture, drawing, icon, text)
COMPRESSION_LEVEL = 6         # 最高壓縮深度 (0-6，6 能在不損畫質前提下最小化體積)
OUTPUT_FORMAT = ".webp"       # 輸出副檔名
# ==============================================================================


def check_dependencies():
    """檢查系統是否已安裝 FFmpeg"""
    if shutil.which("ffmpeg") is None:
        print("❌ 錯誤: 系統未偵測到 'ffmpeg'！")
        print("💡 請先安裝 FFmpeg 並將其加入系統環境變數 (PATH)。")
        sys.exit(1)


def get_file_size_mb(file_path):
    """取得檔案大小 (MB)"""
    return os.path.getsize(file_path) / (1024 * 1024)


def convert_video_to_webp(input_file, width=DEFAULT_WIDTH, quality=DEFAULT_QUALITY, fps=DEFAULT_FPS, preset=DEFAULT_PRESET):
    # 1. 檢查輸入檔案是否存在
    if not os.path.exists(input_file):
        print(f"❌ 錯誤: 找不到輸入檔案 '{input_file}'")
        sys.exit(1)

    # 2. 設定同目錄輸出檔名 (例如 video.mp4 -> video.webp)
    base_name = os.path.splitext(input_file)[0]
    output_file = f"{base_name}{OUTPUT_FORMAT}"

    # 🔍 覆蓋檢查
    if os.path.exists(output_file):
        response = input(f"⚠️ 檔案 '{output_file}' 已存在！是否覆蓋？ [y/N]: ").strip().lower()
        if response not in ["y", "yes"]:
            print("🛑 已取消轉換。")
            sys.exit(0)

    print(f"🚀 開始處理影片: {input_file}")
    width_str = "跟隨來源 (Source)" if width == 0 else f"{width}px"
    print(f"⚙️  設定 -> 寬度: {width_str} | Quality: {quality} | FPS: {fps} | Preset: {preset}")

    # 3. 組裝 FFmpeg 濾鏡組合
    vf_filters = [f"fps={fps}"]
    if width > 0:
        vf_filters.append(f"scale={width}:-1:flags=lanczos")
    else:
        vf_filters.append("scale=iw:ih:flags=lanczos")

    cmd = [
        "ffmpeg", "-y",
        "-i", input_file,
        "-vf", ",".join(vf_filters),
        "-vcodec", "libwebp",
        "-lossless", "0",
        "-q:v", str(quality),
        "-compression_level", str(COMPRESSION_LEVEL),
        "-preset", preset,
        "-loop", "0",
        output_file
    ]

    # 4. 執行轉換
    try:
        result = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
        if result.returncode != 0:
            print("❌ 轉換失敗，FFmpeg 錯誤訊息:")
            print(result.stderr)
            sys.exit(1)

        final_size = get_file_size_mb(output_file)
        print(f"✅ 轉換完成！輸出檔案: {output_file}")
        print(f"📦 產出檔案大小: {final_size:.2f} MB")

    except Exception as e:
        print(f"❌ 執行時發生異常: {e}")
        sys.exit(1)


def parse_args(args):
    """靈活解析命令列參數 (支援 keyValue 風格與位置參數)"""
    kwargs = {
        "width": DEFAULT_WIDTH,
        "quality": DEFAULT_QUALITY,
        "fps": DEFAULT_FPS,
        "preset": DEFAULT_PRESET
    }

    # 別名對照表 (方便使用者輸入 res / resolution)
    key_aliases = {
        "res": "width",
        "resolution": "width",
        "quality": "quality",
        "q": "quality",
        "fps": "fps",
        "preset": "preset"
    }

    positional_keys = ["width", "quality", "fps", "preset"]
    pos_idx = 0

    for arg in args:
        if "=" in arg:
            # 處理 k=v 風格 (例如 quality=50 或 res=1024)
            k, v = arg.split("=", 1)
            k = k.lower().strip()
            if k in key_aliases:
                target_key = key_aliases[k]
                kwargs[target_key] = int(v) if target_key in ["width", "quality", "fps"] else v
        else:
            # 處理傳統按位置傳參風格
            if pos_idx < len(positional_keys):
                target_key = positional_keys[pos_idx]
                v = arg.strip()
                kwargs[target_key] = int(v) if target_key in ["width", "quality", "fps"] else v
                pos_idx += 1

    return kwargs


if __name__ == "__main__":
    check_dependencies()

    if len(sys.argv) < 2:
        print("\n用法: python webPconvertor.py  [quality=50] [res=1024] [fps=15] [preset=default]")
        print("範例:")
        print("  python webPconvertor.py demo.mp4                          (全預設: 50% 品質, 原圖尺寸)")
        print("  python webPconvertor.py demo.mp4 quality=50 res=1024      (指定品質與解析度)")
        print("  python webPconvertor.py demo.mp4 res=800 quality=75 fps=12  (自由順序組合)")
        print("  python webPconvertor.py demo.mp4 800 75 15 icon           (傳統位置傳參)\n")
        sys.exit(1)

    input_filename = sys.argv[1]
    parsed_params = parse_args(sys.argv[2:])

    convert_video_to_webp(
        input_filename,
        width=parsed_params["width"],
        quality=parsed_params["quality"],
        fps=parsed_params["fps"],
        preset=parsed_params["preset"]
    )