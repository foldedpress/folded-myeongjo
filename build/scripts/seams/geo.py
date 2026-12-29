"""윤곽을 꺾은선으로 펴기, 넓이"""
STEPS = 10


def flat(contour, steps=STEPS):
    pts = []
    for s in contour:
        if len(s) == 2:
            pts.append(s[0])
        else:
            p0, p1, p2, p3 = s
            for i in range(steps):
                t = i / steps; u = 1 - t
                a, b, c, d = u*u*u, 3*u*u*t, 3*u*t*t, t*t*t
                pts.append((a*p0[0]+b*p1[0]+c*p2[0]+d*p3[0], a*p0[1]+b*p1[1]+c*p2[1]+d*p3[1]))
    q = [p for i, p in enumerate(pts) if p != pts[i-1]] if len(pts) > 1 else pts
    return q


def area2(pts):
    return sum(pts[i][0]*pts[(i+1) % len(pts)][1] - pts[(i+1) % len(pts)][0]*pts[i][1] for i in range(len(pts))) / 2
