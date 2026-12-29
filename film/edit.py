"""The cut: which frames of which shot, in which order. Pictures (assemble.py) and sound (score.py) both read this, so they cannot drift apart."""
FPS = 24
# shot, first frame, last frame, frames shared with the shot before it (a dissolve)
CUT = [('shot01', 1, 112, 0), ('shot02', 1, 108, 0), ('shot03', 1, 67, 0),
       ('shot04', 1, 81, 0), ('shot05', 2, 104, 2), ('shot06', 3, 86, 7), ('shot07', 1, 84, 2),
       ('shot08', 1, 120, 0), ('shot09', 1, 112, 7), ('shot10', 1, 96, 5), ('shot11', 1, 98, 7), ('shot12', 1, 102, 7), ('shot13', 1, 107, 5), ('shot14', 1, 100, 6),
       ('shot15', 1, 96, 0), ('shot16', 8, 95, 0), ('shot17', 1, 248, 0)]
LEAD, FADE_IN, FADE_OUT, CREDIT = 14, 22, 26, 96                                 # black before; fade up; fade to black at the end; credit lines on black
SEG, n = [], LEAD                                                                # (shot, first, last, frame of the film on which it starts, dissolve)
for s, a, b, m in CUT: n -= m; SEG.append((s, a, b, n, m)); n += b - a + 1
END_PICTURE = n; TOTAL = END_PICTURE + CREDIT
START = {s: (a, k) for s, a, b, k, m in SEG}; LASTF = {s: b for s, a, b, k, m in SEG}


TITLE = START['shot17'][1] + 104 - 1                                             # frame of the film on which the title begins to show


def at(shot, frame): a, k = START[shot]; return (k + frame - a) / FPS             # seconds into the film


if __name__ == '__main__':
    for s, a, b, k, m in SEG: print(f'{s}  {k / FPS:6.2f} s  {b - a + 1:4d} frames  dissolve {m}')
    print('film', TOTAL, 'frames', round(TOTAL / FPS, 1), 's')
