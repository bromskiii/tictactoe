import db_controller as db

def print_table(headers, rows):
    """Renders SQL results in a clean grid format."""
    if not rows:
        print("\n[!] No records found.")
        return
    widths = [len(str(h)) for h in headers]
    for row in rows:
        for i, val in enumerate(row):
            widths[i] = max(widths[i], len(str(val)))
    header_line = " | ".join(str(h).ljust(widths[i]) for i, h in enumerate(headers))
    print("\n" + header_line + "\n" + "-" * len(header_line))
    for row in rows:
        print(" | ".join(str(val).ljust(widths[i]) for i, val in enumerate(row)))

def run_query(sql, params=None, read_only=True):
    """Executes SQL using the specified security context."""
    conn = db.get_connection(read_only=read_only)
    if not conn: return None, None
    cur = conn.cursor()
    try:
        cur.execute(sql, params)
        if cur.description:
            rows = cur.fetchall()
            headers = [desc[0] for desc in cur.description]
            return headers, rows
        conn.commit()
        return None, None
    except Exception as e:
        print(f"\n[QUERY ERROR] {e}")
        return None, None
    finally:
        cur.close(); conn.close()

def custom_override():
    """Manual reconnaissance mode utilizing the read-only recon_user role."""
    print("\n" + "="*40)
    print("  RAW SQL OVERRIDE (ROLE: RECON_USER)")
    print("="*40)
    print("Available Objects: players, games, settings, moves")
    query = input("\nSQL (SELECT only)> ").strip()
    if query:
        h, r = run_query(query, read_only=True)
        if h: print_table(h, r)

def main_menu():
    while True:
        print("\n" + "="*40 + "\n  DATABASE COMMAND CENTER (RBAC ACTIVE)\n" + "="*40)
        print("1. User Recon (Search Profile + Linked Data)\n2. Global Session Audit (Recent Games)\n3. Leaderboard Analytics (Top 10)\n4. Move Forensics (Inspect Move History)\n5. Raw SQL Override (Custom Query)\n0. Exit Shell")
        choice = input("\nSelect Vector: ").strip()

        if choice == '1':
            target = input("User to Audit: ")
            h, r = run_query("SELECT id, name, email, wins, losses FROM players WHERE name = %s;", (target,))
            if r:
                print_table(h, r)
                uid = r[0][0]
                h2, r2 = run_query("SELECT id, start_time, outcome FROM games WHERE player1_id = %s OR player2_id = %s LIMIT 5;", (uid, uid))
                print_table(h2, r2)
        elif choice == '2':
            h, r = run_query("SELECT g.id, g.start_time, p1.name as P1, p2.name as P2, g.outcome FROM games g LEFT JOIN players p1 ON g.player1_id = p1.id LEFT JOIN players p2 ON g.player2_id = p2.id ORDER BY g.start_time DESC LIMIT 10;")
            print_table(h, r)
        elif choice == '3':
            h, r = run_query("SELECT name, wins, losses FROM players ORDER BY wins DESC LIMIT 10;")
            print_table(h, r)
        elif choice == '4':
            gid = input("Game ID: ")
            h, r = run_query("SELECT move_num, x_coord, y_coord, timestamp FROM moves WHERE game_id = %s ORDER BY move_num;", (gid,))
            print_table(h, r)
        elif choice == '5':
            custom_override()
        elif choice == '0':
            break

if __name__ == "__main__":
    main_menu()