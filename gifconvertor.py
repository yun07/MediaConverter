import os
import sys
import shutil
import subprocess

# ==============================================================================
# ⚙️ 程式預設配置區 (CONFIG) - 可根據需求自由修改
# ==============================================================================
DEFAULT_QUALITY = 50          # 預設品質 (1 - 100，會換算成 Dithering 抖動與演算法強度)
DEFAULT_WIDTH = 0             # 預設寬度 (0 代表跟隨來源 Source Resolution)
DEFAULT_FPS = 15              # 預設影格率 (GIF 建議 12-15 fps 以省容量)
OUTPUT_FORMAT = ".gif"        # 輸出副檔名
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


def convert_video_to_gif(input_file, width=DEFAULT_WIDTH, quality=DEFAULT_QUALITY, fps=DEFAULT_FPS):
    # 1. 檢查輸入檔案是否存在
    if not os.path.exists(input_file):
        print(f"❌ 錯誤: 找不到輸入檔案 '{input_file}'")
        sys.exit(1)

    # 2. 設定同目錄輸出檔名
    base_name = os.path.splitext(input_file)[0]
    output_file = f"{base_name}{OUTPUT_FORMAT}"

    # 🔍 覆蓋檢查
    if os.path.exists(output_file):
        response = input(f"⚠️ 檔案 '{output_file}' 已存在！是否覆蓋？ [y/N]: ").strip().lower()
        if response not in ["y", "yes"]:
            print("🛑 已取消轉換。")
            sys.exit(0)

    print(f"🚀 開始將影片轉為 GIF: {input_file}")
    width_str = "跟隨來源 (Source)" if width == 0 else f"{width}px"
    print(f"⚙️  設定 -> 寬度: {width_str} | Quality: {quality} | FPS: {fps}")

    # 3. 根據 Quality 選擇 Dither 抖動演算法 (Quality 越高，選用越細緻的抖動，低 Quality 則省體積)
    if quality >= 75:
        dither_mode = "sierra2_4a"
    elif quality >= 40:
        dither_mode = "bayer:bayer_scale=3"
    else:
        dither_mode = "none"

    # 4. 組裝高品質 Palette 雙階段濾鏡
    # scale: -1 保持比例
    scale_filter = f"scale={width}:-1:flags=lanczos" if width > 0 else "scale=iw:ih:flags=lanczos"
    
    # 使用 split 生成調色盤 (palettegen) 並套用 (paletteuse)
    filter_complex = (
        f"fps={fps},{scale_filter},split[s0][s1];"
        f"[s0]palettegen=stats_mode=diff[p];"
        f"[s1][p]paletteuse=dither={dither_mode}"
    )

    cmd = [
        "ffmpeg", "-y",
        "-i", input_file,
        "-vf", filter_complex,
        output_file
    ]

    # 5. 執行轉換
    try:
        result = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
        if result.returncode != 0:
            print("❌ 轉換失敗，FFmpeg 錯誤訊息:")
            print(result.stderr)
            sys.exit(1)

        final_size = get_file_size_mb(output_file)
        print(f"✅ 轉換完成！輸出檔案: {output_file}")
        print(f"📦 產出檔案大小: {final_size:.2f} MB")
        
        if final_size > 15:
            print("⚠️ 提醒: GIF 檔案大於 15MB，在 Behance 讀取可能會較慢，建議縮小 res 或調低 fps。")

    except Exception as e:
        print(f"❌ 執行時發生異常: {e}")
        sys.exit(1)


def parse_args(args):
    """解析命令列參數 (支援 keyValue 風格與位置參數)"""
    kwargs = {
        "width": DEFAULT_WIDTH,
        "quality": DEFAULT_QUALITY,
        "fps": DEFAULT_FPS
    }

    key_aliases = {
        "res": "width",
        "resolution": "width",
        "quality": "quality",
        "q": "quality",
        "fps": "fps"
    }

    positional_keys = ["width", "quality", "fps"]
    pos_idx = 0

    for arg in args:
        if "=" in arg:
            k, v = arg.split("=", 1)
            k = k.lower().strip()
            if k in key_aliases:
                target_key = key_aliases[k]
                kwargs[target_key] = int(v)
        else:
            if pos_idx < len(positional_keys):
                target_key = positional_keys[pos_idx]
                kwargs[target_key] = int(arg.strip())
                pos_idx += 1

    return kwargs


if __name__ == "__main__":
    check_dependencies()

    if len(sys.argv) < 2:
        print("\n用法: python gifconvertor.py  [quality=50] [res=1024] [fps=15]")
        print("範例:")
        print("  python gifconvertor.py demo.mp4                          (全預設: 50% 品質, 原圖尺寸)")
        print("  python gifconvertor.py demo.mp4 quality=50 res=800       (指定品質與 800px 寬度)")
        print("  python gifconvertor.py demo.mp4 res=600 fps=12 quality=70 (自由順序組合)\n")
        sys.exit(1)

    input_filename = sys.argv[1]
    parsed_params = parse_args(sys.argv[2:])

    convert_video_to_gif(
        input_filename,
        width=parsed_params["width"],
        quality=parsed_params["quality"],
        fps=parsed_params["fps"]
    )
    