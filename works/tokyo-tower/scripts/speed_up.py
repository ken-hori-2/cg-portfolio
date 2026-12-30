"""完成動画を1.5倍速（24コマ/秒 -> 36コマ/秒、コマは間引かない）にし、最後だけなめらかに減速させて延ばす。
usage: speed_up.py <元の動画> <音.wav> <出力.mp4> [延ばす秒=1] [減速を始めるコマ=896]
音は mix_audio.sh <音.wav> --x1.5 --hold=<延ばす秒> で作る。減速の区間は、カメラがほぼ止まっている所を選ぶ（隣のコマと混ぜるため）。
"""
import subprocess as sp, sys
import numpy as np

src, wav, out = sys.argv[1:4]; hold = float(sys.argv[4]) if len(sys.argv) > 4 else 1.0; cut = int(sys.argv[5]) if len(sys.argv) > 5 else 896
W, H, FPS = 1080, 1920, 36; size = W * H * 3 // 2
TC = np.s_[96:176, 790:1040]                             # 右上の時刻とコマ番号（captions.py の表示位置）
rd = sp.Popen(["ffmpeg", "-v", "error", "-i", src, "-map", "0:v", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-"], stdout=sp.PIPE)
wr = sp.Popen(["ffmpeg", "-v", "error", "-n", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-s", f"{W}x{H}", "-r", str(FPS), "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", "-i", "-", "-i", wav,
               "-c:v", "libx264", "-crf", "15", "-preset", "fast", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", out], stdin=sp.PIPE)
tail, i = [], 0
while len(b := rd.stdout.read(size)) == size:
    if i < cut: wr.stdin.write(b)
    else: tail.append(np.frombuffer(b, np.uint8).astype(np.float32))
    i += 1
last = len(tail) - 1; m = len(tail) + round(hold * FPS); c = (m - 1 - last) / (m - 1) ** 2             # 位置 = k - c k^2: 元の速さで入り、最後のコマで止まりかける
assert 2 * c * (m - 1) <= 1, "延ばす秒に対して減速の区間が短い（逆戻りする）"
for k in range(m):
    s = min(k - c * k * k, last); a = int(s); f = s - a
    x = tail[a].copy() if f < 1e-6 or a == last else tail[a] * (1 - f) + tail[a + 1] * f
    x[:W * H].reshape(H, W)[TC] = tail[min(round(s), last)][:W * H].reshape(H, W)[TC]                  # 数字は混ぜると二重に見えるので、近い方のコマをそのまま使う
    wr.stdin.write(x.round().astype(np.uint8).tobytes())
wr.stdin.close(); sys.exit(rd.wait() or wr.wait() or print(f"{cut + m} frames, {(cut + m) / FPS:.3f} s"))
