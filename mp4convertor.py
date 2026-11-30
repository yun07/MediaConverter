import os
import sys
import shutil
import subprocess

# ==============================================================================
# ⚙️ 程式預設配置區 (CONFIG) - 可根據需求自由修改
# ==============================================================================
DEFAULT_QUALITY = 50          # 預設品質 (0 - 100%)
DEFAULT_WIDTH = 0             # 預設寬度 (0 代表跟隨來源 Source)
DEFAULT_REMOVE_AUDIO = False  # 預設是否移除音軌 (True: 靜音 / False: 保留聲音)
DEFAULT_PRESET = "medium"     # 預設編碼速度 preset (ultrafast, fast, medium, slow)
BG_COLOR = "black"            # 帶有 Alpha (透明) 通道時的背景填充顏色
OUTPUT_FORMAT = ".mp4"        # 輸出副檔名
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


def quality_to_crf(quality_percent):
    """將 0-100% 的品質換算為 H.264 的 CRF (51 - 0)"""
    q = max(0, min(100, quality_percent))
    crf = round(51 * (1 - q / 100))
    return crf


def convert_to_mp4(input_file, quality=DEFAULT_QUALITY, width=DEFAULT_WIDTH, remove_audio=DEFAULT_REMOVE_AUDIO, preset=DEFAULT_PRESET):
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

    # 3. 換算 CRF
    crf = quality_to_crf(quality)

    print(f"🚀 開始轉換影片: {input_file}")
    width_str = "跟隨來源 (Source)" if width == 0 else f"{width}px"
    print(f"⚙️  設定 -> 品質: {quality}% (CRF={crf}) | 寬度: {width_str} | 靜音: {remove_audio} | Preset: {preset}")
    print(f"🎨 已啟用 Alpha 通道相容模式 (透明區域將自動填充【{BG_COLOR}】背景)")

    # 4. 組裝 FFmpeg 濾鏡組合 (黑底鋪墊 + 縮放 + 格式轉換)
    vf_chain = []

    if width > 0:
        vf_chain.append(f"scale={width}:-2:flags=lanczos")

    filter_complex_str = ",".join(vf_chain)
    if filter_complex_str:
        filter_complex_str += ","
    
    # split + drawbox (填黑底) + overlay + format=yuv420p
    filter_complex_str += f"split[main][alpha_src];[main]drawbox=c={BG_COLOR}:replace=1[bg];[bg][alpha_src]overlay=shortest=1,format=yuv420p"

    cmd = ["ffmpeg", "-y", "-i", input_file]
    cmd.extend(["-filter_complex", filter_complex_str])

    # 編碼設定
    cmd.extend([
        "-vcodec", "libx264",
        "-crf", str(crf),
        "-preset", preset,
        "-movflags", "+faststart"  # 支援網頁邊下載邊串流播放
    ])

    # 聲音處理
    if remove_audio:
        cmd.append("-an")
    else:
        cmd.extend(["-acodec", "aac", "-b:a", "128k"])

    cmd.append(output_file)

    # 5. 執行轉換
    try:
        result = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
        if result.returncode != 0:
            print("❌ 轉換失敗，FFmpeg 錯誤訊息:")
            print(result.stderr)
            sys.exit(1)

        final_size = get_file_size_mb(output_file)
        print(f"✅ 轉換成功！輸出檔案: {output_file}")
        print(f"📦 產出檔案大小: {final_size:.2f} MB")

    except Exception as e:
        print(f"❌ 執行時發生異常: {e}")
        sys.exit(1)


if __name__ == "__main__":
    check_dependencies()

    if len(sys.argv) < 2:
        print("\n用法: python mp4convertor.py  [quality] [width] [remove_audio] [preset]")
        print("範例:")
        print("  python mp4convertor.py input.mov                 (全預設: 50% 品質, 原圖尺寸, 保留聲音)")
        print("  python mp4convertor.py input.mov 75              (75% 品質, 原圖尺寸)")
        print("  python mp4convertor.py input.mov 50 800 true     (50% 品質, 800px 寬, 靜音無聲)\n")
        sys.exit(1)

    input_filename = sys.argv[1]
    
    # 選填參數解析 (無帶入則讀取最頂部的 CONFIG 預設值)
    img_quality = int(sys.argv[2]) if len(sys.argv) > 2 else DEFAULT_QUALITY
    res_width = int(sys.argv[3]) if len(sys.argv) > 3 else DEFAULT_WIDTH
    
    no_audio = DEFAULT_REMOVE_AUDIO
    if len(sys.argv) > 4:
        no_audio = sys.argv[4].lower() in ["true", "1", "yes", "y"]
        
    encoder_preset = sys.argv[5] if len(sys.argv) > 5 else DEFAULT_PRESET

    convert_to_mp4(input_filename, img_quality, res_width, no_audio, encoder_preset)