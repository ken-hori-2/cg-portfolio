"""制作過程版の時間割(コマ)。1拍=21コマ、1小節=84コマ、全8小節=28秒。描画・字幕・音がすべてここを見る"""
N,FPS,BEAT=672,24,21
FIN0,REW,LAY,PIL,NUKI,SHIM,KASA,ROPE_=0,48,84,115,168,189,210,231
LAN,NOI,ERO,TRE,LOOK,DUSK,LIT,SPR,SUM,AUT=252,294,336,378,420,462,504,546,588,630
def idx(f):
    """制作過程版のコマ → 四季本編のコマ番号(カメラの位置)。最後の秋がそのまま冒頭へ続く"""
    if f<REW: return 294+f
    if f<=SPR: return 84-(SPR-f)
    if f<=AUT: return 84+2*(f-SPR)
    return 252+f-AUT
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(max(0.,min(1.,(x-a)/(b-a))))
