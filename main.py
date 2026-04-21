from sense_hat import SenseHat
import db_controller as db
import tictactoe_logic as logic
import bcrypt, time, re

# Hardware Colors
G = [0, 255, 0]; Y = [255, 255, 0]; B = [0, 0, 255]; O = [255, 165, 0]; X = [0, 0, 0]; R = [255, 0, 0]; Y_ = [85, 85, 0]
sense = SenseHat()

def draw_box(display, index, color):
    r_s = (index // 3) * 3; c_s = (index % 3) * 3
    for r in range(r_s, r_s + 2):
        for c in range(c_s, c_s + 2): display[r * 8 + c] = color

def flash_red(): sense.clear(R); time.sleep(0.3); sense.clear()

def ai_flicker(idx, type):
    r, c = (idx // 3) * 3, (idx % 3) * 3
    if type == 'gold':
        sense.set_pixel(c, r, Y_); sense.set_pixel(c+1, r, Y_); sense.set_pixel(c, r+1, Y_)
    elif type == 'proc':
        # Blink the corner LED to show the AI is thinking about this cell
        sense.set_pixel(c+1, r+1, R); time.sleep(0.001)
        sense.set_pixel(c+1, r+1, B); time.sleep(0.001)
        sense.set_pixel(c+1, r+1, X)

def render_board(board, cursor):
    display = [X]*64
    for i in range(8):
        display[i*8+2] = display[i*8+5] = G; display[16+i] = display[40+i] = G
    for i, val in enumerate(board):
        if val != 0: draw_box(display, i, B if val == 1 else O)
    draw_box(display, cursor, Y); sense.set_pixels(display)

def validate(email, pwd):
    if not re.match(r"[^@]+@[^@]+\.[^@]+", email): return False, "Invalid Email"
    if len(pwd) < 6 or not any(c.isdigit() for c in pwd): return False, "Weak PW"
    return True, ""

def login_gate(p_num):
    attempts = 0
    while True:
        name = input(f"\n[P{p_num}] Identity (Blank for Guest): ").strip()
        if not name: return db.get_static_guest(p_num)
        uid, hashed = db.auth_user(name)
        if not uid:
            print("--- New Identity Registration ---")
            email = input("Email: "); pwd = input("Password: ")
            ok, msg = validate(email, pwd)
            if not ok: print(f"[REJECTED] {msg}"); flash_red(); continue
            uid, _ = db.auth_user(name, email, pwd, True); return uid, name
        else:
            if not hashed: return uid, name
            while attempts < 3:
                pwd = input(f"Passkey for {name}: ")
                if bcrypt.checkpw(pwd.encode('utf-8'), hashed.encode('utf-8')): return uid, name
                attempts += 1; flash_red(); print(f"Denied. {3-attempts} left.")
            print("Access Locked."); attempts = 0

def main():
    try:
        sense.clear()
        print("\n1: Weak AI | 2: Intelligent AI | 3: PvP")
        choice = input("Select Mode: ")
        p1_id, p1_name = login_gate(1); p2_id, p2_name = (None, "AI")
        if choice == "3": p2_id, p2_name = login_gate(2)
        diff = {"1":"Weak", "2":"Intelligent", "3":"PvP"}.get(choice, "Weak")
        gid = db.init_game(p1_id, "Session", diff, p2_id)
        board = [0]*9; cursor = 0; turn = 1; m_count = 0
        while True:
            render_board(board, cursor)
            if choice == "3" or turn == 1:
                moved = False; cur_id = p1_id if turn == 1 else p2_id
                print(f"Turn: {p1_name if turn == 1 else p2_name}")
                while not moved:
                    event = sense.stick.wait_for_event()
                    if event.action == "pressed":
                        if event.direction == "up": cursor = (cursor - 3) % 9
                        elif event.direction == "down": cursor = (cursor + 3) % 9
                        elif event.direction == "left": cursor = (cursor // 3) * 3 + (cursor - 1) % 3
                        elif event.direction == "right": cursor = (cursor // 3) * 3 + (cursor + 1) % 3
                        elif event.direction == "middle" and board[cursor] == 0:
                            board[cursor] = turn; db.log_move(gid, cur_id, m_count, cursor%3, cursor//3); moved = True
                    render_board(board, cursor)
            else:
                idx = logic.get_ai_move(board, diff, ai_flicker)
                if idx is not None:
                    board[idx] = 2; db.log_move(gid, None, m_count, idx%3, idx//3); time.sleep(0.1)
            m_count += 1; res = logic.check_winner(board)
            if res: break
            turn = 2 if turn == 1 else 1
        win_id = p1_id if res == 1 else (p2_id if res == 2 else None)
        msg = "DRAW" if res == 'Draw' else f"{p1_name if res == 1 else p2_name} WINS"
        db.end_game(gid, p1_id, p2_id, win_id, msg); sense.show_message(msg, scroll_speed=0.05); print(msg)
        for pid in [p1_id, p2_id]:
            if pid:
                s = db.get_player_stats(pid); total = s['W'] + s['L'] + s['D']
                rate = (s['W']/total)*100 if total > 0 else 0
                print(f"[{s['name']}] Record: {s['W']}W-{s['L']}L-{s['D']}D | WinRate: {rate:.1f}%")
    except Exception as e:
        print(f"\n[CRITICAL] {e}. Recovering..."); time.sleep(2); main()

if __name__ == "__main__": main()
