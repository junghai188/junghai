import os, random, asyncio, webbrowser
from nicegui import ui, app

scr, vs_ai = 'menu', True
init_b = lambda: [['B' if r<2 and (r+c)%2 else ('W' if r>5 and (r+c)%2 else '') for c in range(8)] for r in range(8)]
board, turn, sel, must = init_b(), 'W', None, None
own = lambda p: p[0] if p else None
clients = set()

def sync():
    for fn in list(clients):
        try: fn()
        except Exception: clients.discard(fn)

def get_caps(r, c, b):
    p = b[r][c]
    if not p: return []
    me, opp, res = own(p), ('B' if own(p)=='W' else 'W'), []
    if len(p)==1:
        dr = -1 if me=='W' else 1
        for dc in (-1, 1):
            mr, mc, lr, lc = r+dr, c+dc, r+2*dr, c+2*dc
            if 0<=lr<8 and 0<=lc<8 and own(b[mr][mc])==opp and b[lr][lc]=='': res.append(((lr, lc), (mr, mc)))
    else:
        for dr in (-1, 1):
            for dc in (-1, 1):
                s, ep = 1, None
                while 0<=r+dr*s<8 and 0<=c+dc*s<8:
                    nr, nc = r+dr*s, c+dc*s
                    if not ep:
                        if b[nr][nc]=='': s += 1
                        elif own(b[nr][nc])==opp: ep = (nr, nc); s += 1
                        else: break
                    else:
                        if b[nr][nc]=='': res.append(((nr, nc), ep))
                        break
    return res

def get_moves(r, c, b):
    p = b[r][c]
    if not p: return []
    me, res = own(p), []
    if len(p)==1:
        dr = -1 if me=='W' else 1
        for dc in (-1, 1):
            if 0<=r+dr<8 and 0<=c+dc<8 and b[r+dr][c+dc]=='': res.append((r+dr, c+dc))
    else:
        for dr in (-1, 1):
            for dc in (-1, 1):
                s = 1
                while 0<=r+dr*s<8 and 0<=c+dc*s<8 and b[r+dr*s][c+dc*s]=='': res.append((r+dr*s, c+dc*s)); s += 1
    return res

forced_caps = lambda pl, b: {(r, c): get_caps(r, c, b) for r in range(8) for c in range(8) if own(b[r][c])==pl and get_caps(r, c, b)}

def winner():
    if sum(r.count('W')+r.count('WK') for r in board)==0: return "🏆 ฝาช้างชนะ!"
    if sum(r.count('B')+r.count('BK') for r in board)==0: return "🏆 ฝาคาราบาวชนะ!"
    if not any(get_caps(r, c, board) or get_moves(r, c, board) for r in range(8) for c in range(8) if own(board[r][c])==turn):
        return f"🏆 {'ฝาช้าง' if turn=='W' else 'ฝาคาราบาว'}ชนะ!"

async def ai_turn():
    global turn, must
    await asyncio.sleep(0.4)
    while turn=='B' and not winner():
        fc = forced_caps('B', board)
        if fc:
            sr, sc = must if (must and must in fc) else random.choice(list(fc.keys()))
            (tr, tc), (er, ec) = random.choice(fc[(sr, sc)])
            p = board[sr][sc]
            board[sr][sc], board[er][ec], board[tr][tc] = '', '', p
            if get_caps(tr, tc, board): must = (tr, tc); sync(); await asyncio.sleep(0.3)
            else:
                if p=='B' and tr==7: board[tr][tc] = 'BK'
                must, turn = None, 'W'; sync(); break
        else:
            mvs = [((r, c), m) for r in range(8) for c in range(8) if own(board[r][c])=='B' for m in get_moves(r, c, board)]
            if not mvs: break
            (sr, sc), (tr, tc) = random.choice(mvs)
            p = board[sr][sc]
            board[sr][sc], board[tr][tc] = '', ('BK' if p=='B' and tr==7 else p)
            turn = 'W'; sync(); break

async def click_game(r, c, side='ALL'):
    global sel, turn, must
    if winner() or (vs_ai and turn=='B'): return
    if not vs_ai and side!='ALL' and turn!=side: return ui.notify('ยังไม่ถึงตาของคุณ!', type='info')
    fc = forced_caps(turn, board)
    if own(board[r][c])==turn:
        if must and (r, c)!=must: return
        if fc and (r, c) not in fc: return ui.notify('บังคับกิน!', type='warning')
        sel = (r, c); sync(); return
    if sel and board[r][c]=='':
        sr, sc = sel; moved = end_t = False
        if fc and (r, c) in dict(fc.get((sr, sc), [])):
            er, ec = dict(fc[(sr, sc)])[(r, c)]
            p = board[sr][sc]
            board[sr][sc], board[er][ec], board[r][c], moved = '', '', p, True
            if get_caps(r, c, board): sel = must = (r, c)
            else:
                if p=='W' and r==0: board[r][c] = 'WK'
                elif p=='B' and r==7: board[r][c] = 'BK'
                sel = must = None; turn = 'B' if turn=='W' else 'W'; end_t = True
        elif not fc and (r, c) in get_moves(sr, sc, board):
            p = board[sr][sc]
            board[sr][sc], board[r][c], moved, end_t = '', ('WK' if p=='W' and r==0 else ('BK' if p=='B' and r==7 else p)), True, True
            sel = None; turn = 'B' if turn=='W' else 'W'
        if moved:
            sync()
            if end_t and vs_ai and turn=='B': await ai_turn()

def reset(ai=None):
    global board, turn, sel, must, vs_ai
    if ai is not None: vs_ai = ai
    board, turn, sel, must = init_b(), 'W', None, None; sync()

LESSONS = {
    'p5': {'name': 'หมาก 5 แต้ม', 'desc': 'เรียง 8 ตัว (22, 23, 24, 26, 29, 30, 31, 32)', 'steps': [
        {'from': (6, 1), 'to': (5, 2), 'hint': '1/3: เดิน 25 ขึ้น 22 เปิดปีกซ้าย', 'bot': ((2, 7), (3, 6))},
        {'from': (6, 5), 'to': (5, 4), 'hint': '2/3: เดิน 27 ขึ้น 23 ปิดปีกขวา', 'bot': ((1, 6), (2, 7))},
        {'from': (6, 7), 'to': (5, 6), 'hint': '3/3: เดิน 28 ขึ้น 24 ครบ 8 ตัวตามภาพ!', 'bot': None}]},
    'p6': {'name': 'หมาก 6 แต้ม', 'desc': 'เรียง 8 ตัว (18, 22, 23, 24, 26, 30, 31, 32)', 'steps': [
        {'from': (6, 1), 'to': (5, 2), 'hint': '1/6: เดิน 25 ขึ้น 22 เปิดทางขึ้นยอด', 'bot': ((2, 7), (3, 6))},
        {'from': (5, 2), 'to': (4, 3), 'hint': '2/6: ดัน 22 ขึ้น 18 (ยอดบนสุด)', 'bot': ((1, 6), (2, 7))},
        {'from': (7, 0), 'to': (6, 1), 'hint': '3/6: ดึง 29 ขึ้น 25 เตรียมเติมปีกซ้าย', 'bot': ((2, 5), (3, 4))},
        {'from': (6, 1), 'to': (5, 2), 'hint': '4/6: ดัน 25 ขึ้น 22 (เข้าปีกซ้าย)', 'bot': ((1, 4), (2, 5))},
        {'from': (6, 5), 'to': (5, 4), 'hint': '5/6: เดิน 27 ขึ้น 23 (เข้าจุดกลาง)', 'bot': ((2, 3), (3, 2))},
        {'from': (6, 7), 'to': (5, 6), 'hint': '6/6: เดิน 28 ขึ้น 24 (เข้าปีกขวา) ครบ 8 ตัว!', 'bot': None}]},
    'std': {'name': 'มาตรฐาน', 'desc': 'ยึดจุด 18 กลางกระดาน รุกรับสมดุล', 'steps': [
        {'from': (6, 1), 'to': (5, 2), 'hint': '1/3: เดิน 25-22 เปิดทางเข้ากลาง', 'bot': ((2, 7), (3, 6))},
        {'from': (5, 2), 'to': (4, 3), 'hint': '2/3: เดิน 22-18 ยึดจุดศูนย์กลาง', 'bot': ((1, 6), (2, 7))},
        {'from': (7, 0), 'to': (6, 1), 'hint': '3/3: เดิน 29-25 หนุนหลัง จบสูตร!', 'bot': None}]},
    'three': {'name': 'สามตัวเรียง', 'desc': 'เรียง 3 ตัวแนวทแยง ทะลวงแนวรับ', 'steps': [
        {'from': (6, 3), 'to': (5, 2), 'hint': '1/4: เปิด 26-22 ขึ้นซ้าย', 'bot': ((2, 7), (3, 6))},
        {'from': (5, 2), 'to': (4, 3), 'hint': '2/4: ดัน 22-18 ขึ้นกลางกระดาน', 'bot': ((1, 6), (2, 7))},
        {'from': (6, 1), 'to': (5, 2), 'hint': '3/4: เดิน 25-22 ต่อแถวตัวที่ 2', 'bot': ((0, 7), (1, 6))},
        {'from': (7, 0), 'to': (6, 1), 'hint': '4/4: เดิน 29-25 ปิดท้ายสามตัวเรียง!', 'bot': None}]}
}

t_cat, t_step, t_key, t_idx, t_b, t_sel, t_done, t_sub = 'openings', 1, 'p5', 0, [['']*8 for _ in range(8)], None, False, 0

def set_tut(cat='openings', step=1, key='p5'):
    global t_cat, t_step, t_key, t_idx, t_b, t_sel, t_done, t_sub
    t_cat, t_step, t_key, t_idx, t_done, t_sub = cat, step, key, 0, False, 0
    if cat=='openings':
        t_b = init_b(); t_sel = LESSONS[key]['steps'][0]['from']
    else:
        t_b = [['']*8 for _ in range(8)]; t_sel = None
        if step==1: t_b[5][2] = 'W'
        elif step==2: t_b[5][2], t_b[4][3] = 'W', 'B'
        elif step==3: t_b[1][2] = 'W'

def click_tut(r, c, ref):
    global t_sel, t_done, t_sub, t_idx
    if t_done: return
    if t_cat=='openings':
        ls = LESSONS[t_key]; st = ls['steps'][t_idx]; r1, c1 = st['from']; r2, c2 = st['to']
        if (r, c)==(r1, c1): t_sel = (r, c); ref(); return
        if t_sel==(r1, c1) and (r, c)==(r2, c2):
            t_b[r2][c2], t_b[r1][c1] = t_b[r1][c1], ''
            if st['bot']: (br1, bc1), (br2, bc2) = st['bot']; t_b[br2][bc2], t_b[br1][bc1] = t_b[br1][bc1], ''
            t_idx += 1
            if t_idx >= len(ls['steps']): t_sel, t_done = None, True
            else: t_sel = ls['steps'][t_idx]['from']
            ref()
        return
    if own(t_b[r][c])=='W': t_sel = (r, c); ref(); return
    if t_sel and t_b[r][c]=='':
        sr, sc = t_sel; p = t_b[sr][sc]
        if t_step==1 and (r, c) in get_moves(sr, sc, t_b): t_b[r][c], t_b[sr][sc], t_sel, t_done = p, '', None, True
        elif t_step==2 and (r, c) in dict(get_caps(sr, sc, t_b)):
            er, ec = dict(get_caps(sr, sc, t_b))[(r, c)]; t_b[r][c], t_b[sr][sc], t_b[er][ec], t_sel, t_done = p, '', '', None, True
        elif t_step==3:
            if t_sub==0 and (r, c) in get_moves(sr, sc, t_b) and r==0: t_b[r][c], t_b[sr][sc], t_sel, t_sub = 'WK', '', (r, c), 1
            elif t_sub==1 and (r, c) in get_moves(sr, sc, t_b): t_b[r][c], t_b[sr][sc], t_sel, t_done = 'WK', '', None, True
    ref()

def draw_p(p):
    if not p: return
    is_w, is_k = own(p)=='W', p.endswith('K')
    base = os.path.dirname(os.path.abspath(__file__))
    name = 'carabao' if is_w else 'chang'
    ext = next((e for e in ('.png', '.jpg', '.jpeg') if os.path.exists(os.path.join(base, name + e))), None)
    if ext:
        bc = '#dc2626' if is_w else '#15803d'
        with ui.element('div').style(f'position:relative;width:42px;height:42px;border-radius:50%;overflow:hidden;border:2px solid {bc};box-shadow:0 2px 5px #0009;cursor:pointer;'):
            ui.image(f'/img/{name}{ext}').style('width:100%;height:100%;object-fit:cover;transform:scale(1.18);' + ('filter:brightness(0.45);' if is_k else ''))
            if is_k: ui.label('★').style('position:absolute;inset:0;display:flex;align-items:center;justify-content:center;color:#ffd700;font-size:20px;font-weight:bold;')
    else:
        rim = 'repeating-conic-gradient(#dc2626 0 8deg,#7f1d1d 8deg 17.1deg)' if is_w else 'repeating-conic-gradient(#15803d 0 8deg,#052e16 8deg 17.1deg)'
        face = 'radial-gradient(circle at 35% 35%,#fff,#cbd5e1 85%)' if is_k else ('radial-gradient(circle,#e5e7eb 35%,#dc2626 85%)' if is_w else 'radial-gradient(circle,#166534 45%,#052e16)')
        tc, txt, fs = ('#dc2626' if is_w else '#15803d', '★', '16px') if is_k else (('#7f1d1d', 'คาราบาว', '7.5px') if is_w else ('#fef08a', 'ช้าง', '10px'))
        with ui.element('div').style(f'background:{rim};width:42px;height:42px;border-radius:50%;display:flex;align-items:center;justify-content:center;box-shadow:0 2px 5px #0009;cursor:pointer;'):
            ui.label(txt).style(f'background:{face};border:1.5px solid #facc15;color:{tc};width:32px;height:32px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:{fs};font-weight:900;user-select:none;')

def go(s, ai=True):
    global scr; scr = s
    if s=='game': reset(ai)
    elif s=='tutorial': set_tut('openings', 1, 'p5'); sync()
    else: sync()

@ui.page('/')
def main():
    bg = 'https://unsplash.com'
    ui.query('body').style(f'background:linear-gradient(#0007,#0007),url("{bg}") center/cover fixed;')
    cfg = {'side': 'ALL'}

    @ui.refreshable
    def view():
        cs = 'background:rgba(255,255,255,0.93);backdrop-filter:blur(6px);padding:20px;border-radius:16px;box-shadow:0 10px 25px #0007;align-items:center;'
        bd = 'display:grid;grid-template-columns:repeat(8,50px);border:7px solid #5c3a21;border-radius:6px;margin-top:8px;'
        if scr=='menu':
            with ui.card().style(cs + 'width:360px;text-align:center;margin-top:40px;'):
                ui.label('⚫⚪ หมากฮอสไทย').style('font-size:28px;font-weight:bold;color:#3e2723;margin-bottom:12px;')
                ui.button('🤖 เล่นกับ AI', on_click=lambda: go('game', True)).style('width:100%;height:45px;font-size:16px;background:#2e7d32 !important;color:white;margin-bottom:8px;')
                ui.button('🌐 เล่น 2 คน / ออนไลน์', on_click=lambda: go('game', False)).style('width:100%;height:45px;font-size:16px;background:#ef6c00 !important;color:white;margin-bottom:8px;')
                ui.button('📖 ฝึกเล่น (กติกา & สูตรเปิด)', on_click=lambda: go('tutorial')).style('width:100%;height:45px;font-size:16px;background:#1565c0 !important;color:white;')
        elif scr=='tutorial':
            with ui.card().style(cs + 'margin-top:10px;'):
                with ui.row().style('gap:8px;margin-bottom:6px;'):
                    ui.button('♟️ สูตรเดินเปิด', on_click=lambda: (set_tut('openings', 1, 'p5'), view.refresh())).style(f"background:{'#1565c0' if t_cat=='openings' else '#90caf9'} !important;color:white;")
                    ui.button('📘 กติกาพื้นฐาน', on_click=lambda: (set_tut('basic', 1), view.refresh())).style(f"background:{'#1565c0' if t_cat=='basic' else '#90caf9'} !important;color:white;")
                vt = set()
                if t_cat=='openings':
                    with ui.row().style('gap:6px;flex-wrap:wrap;justify-content:center;margin-bottom:6px;'):
                        for k, v in LESSONS.items():
                            ui.button(v['name'], on_click=lambda x=k: (set_tut('openings', 1, x), view.refresh())).style(f"background:{'#2e7d32' if t_key==k else '#e0e0e0'} !important;color:{'white' if t_key==k else '#333'};font-size:12px;")
                    ls = LESSONS[t_key]; ui.label(f"{ls['name']}: {ls['desc']}").style('font-weight:bold;font-size:14px;')
                    if not t_done:
                        st = ls['steps'][t_idx]; ui.label(st['hint']).style('background:#e8f5e9;padding:6px 12px;border-radius:8px;font-size:13px;')
                        if t_sel==st['from']: vt.add(st['to'])
                else:
                    txt = {1: '1/3: คลิกฝาคาราบาวแล้วเดินเฉียงไปข้างหน้า', 2: '2/3: กระโดดข้ามกินฝาช้าง', 3: '3/3: ขึ้นแถวบนสุดเข้าฮอส (★) แล้วลองเหาะยาว'}
                    ui.label(txt[t_step]).style('background:#e3f2fd;padding:6px 12px;border-radius:8px;font-weight:bold;font-size:13px;')
                    if t_sel and not t_done:
                        if t_step==1 or (t_step==3 and t_sub==1): vt = set(get_moves(*t_sel, t_b))
                        elif t_step==2: vt = {p for p, _ in get_caps(*t_sel, t_b)}
                        elif t_step==3 and t_sub==0: vt = {(nr, nc) for nr, nc in get_moves(*t_sel, t_b) if nr==0}
                with ui.element('div').style(bd):
                    for r in range(8):
                        for c in range(8):
                            bg_c = '#f6f669' if t_sel==(r, c) else ('#a9d18e' if (r, c) in vt else ('#f0d9b5' if (r+c)%2==0 else '#769656'))
                            cell = ui.element('div').style(f'background:{bg_c};width:50px;height:50px;display:flex;align-items:center;justify-content:center;cursor:pointer;')
                            cell.on('click', lambda row=r, col=c: click_tut(row, col, view.refresh))
                            with cell: draw_p(t_b[r][c])
                if t_done:
                    ui.label('🎉 สำเร็จ!').style('font-size:17px;font-weight:bold;color:#2e7d32;margin-top:6px;')
                    if t_cat=='basic' and t_step<3: ui.button('บทถัดไป ➡️', on_click=lambda: (set_tut('basic', t_step+1), view.refresh())).style('background:#2e7d32 !important;color:white;')
                    else: ui.button('🤖 ลองสู้กับ AI', on_click=lambda: go('game', True)).style('background:#2e7d32 !important;color:white;')
                with ui.row().style('margin-top:8px;gap:8px;'):
                    ui.button('🏠 หน้าหลัก', on_click=lambda: go('menu')).props('outline')
                    ui.button('🔄 ฝึกซ้ำ', on_click=lambda: (set_tut(t_cat, t_step, t_key), view.refresh())).props('outline')
        elif scr=='game':
            with ui.card().style(cs + 'margin-top:10px;'):
                if not vs_ai:
                    with ui.row().style('gap:6px;margin-bottom:6px;'):
                        for sk, sl in [('ALL', 'เล่น 2 ฝั่ง'), ('W', 'ฉัน: ฝาคาราบาว'), ('B', 'ฉัน: ฝาช้าง')]:
                            ui.button(sl, on_click=lambda k=sk: (cfg.update({'side': k}), view.refresh())).style(f"background:{'#1565c0' if cfg['side']==sk else '#e0e0e0'} !important;color:{'white' if cfg['side']==sk else '#333'};font-size:12px;")
                w = winner()
                st_t = w if w else (('🤖 ตาคุณ (ฝาคาราบาว)' if turn=='W' else '🤖 AI กำลังคิด...') if vs_ai else f"ตาเดิน: {'ฝาคาราบาว' if turn=='W' else 'ฝาช้าง'}")
                ui.label(st_t + (' (กินต่อ!)' if must else (' (บังคับกิน)' if forced_caps(turn, board) and not w else ''))).style('font-size:18px;font-weight:bold;color:#2c3e50;')
                vt = ({p for p, _ in forced_caps(turn, board).get(sel, [])} if forced_caps(turn, board) else set(get_moves(*sel, board))) if sel else set()
                with ui.element('div').style(bd):
                    for r in range(8):
                        for c in range(8):
                            bg_c = '#f6f669' if sel==(r, c) else ('#a9d18e' if (r, c) in vt else ('#f0d9b5' if (r+c)%2==0 else '#769656'))
                            cell = ui.element('div').style(f'background:{bg_c};width:50px;height:50px;display:flex;align-items:center;justify-content:center;cursor:pointer;')
                            cell.on('click', lambda row=r, col=c: click_game(row, col, cfg['side']))
                            with cell: draw_p(board[r][c])
                with ui.row().style('margin-top:8px;gap:8px;'):
                    ui.button('🏠 หน้าหลัก', on_click=lambda: go('menu')).props('outline')
                    ui.button('🔄 เริ่มใหม่', on_click=lambda: reset())

    clients.add(view.refresh)
    ui.context.client.on_disconnect(lambda: clients.discard(view.refresh))
    with ui.column().style('width:100%;align-items:center;'): view()

app.add_static_files('/img', os.path.dirname(os.path.abspath(__file__)))
ui.run(title='junghai - หมากฮอสไทย', host='0.0.0.0', port=int(os.environ.get('PORT', 7860)), reload=False, show=False)
