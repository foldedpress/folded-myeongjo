# CFF/CFF2 글리프 프로그램의 좌표를 '절대 위치'에서 반올림한다
# fontTools 인스턴서는 상대 이동값을 하나씩 반올림해서 점이 뒤로 갈수록 몇 단위씩 밀린다(꺎의 82번째 점이 5단위).
# 인스턴서를 반올림 없이 돌린 뒤 이 함수로 절대 좌표를 반올림하면 밀림이 없다. 힌트(stem)도 절대 경계로 반올림한다.
from fontTools.cffLib.specializer import programToCommands, generalizeCommands, specializeCommands, commandsToProgram

STEMS = {'hstem', 'vstem', 'hstemhm', 'vstemhm'}


def round_program(program, cff2=True):
    cmds = generalizeCommands(programToCommands(program))
    out = []
    x = y = 0.0          # 실제 위치(소수)
    rx = ry = 0          # 반올림해 쓴 위치
    for op, args in cmds:
        if op in STEMS or (op in ('hintmask', 'cntrmask') and args and not isinstance(args[0], bytes)):
            # 획 경계: 첫 값은 0에서, 다음 값은 앞 획 끝에서 잰다
            pos, rpos, new = 0.0, 0, []
            for i in range(0, len(args) - 1, 2):
                lo = pos + args[i]; hi = lo + args[i + 1]
                rlo, rhi = round(lo), round(hi)
                new += [rlo - rpos, rhi - rlo]
                pos, rpos = hi, rhi
            out.append((op, new))
        elif op == 'rmoveto' or op == 'rlineto':
            x += args[0]; y += args[1]
            nx, ny = round(x), round(y)
            out.append((op, [nx - rx, ny - ry])); rx, ry = nx, ny
        elif op == 'rrcurveto':
            new = []
            for i in range(0, 6, 2):
                x += args[i]; y += args[i + 1]
                nx, ny = round(x), round(y)
                new += [nx - rx, ny - ry]; rx, ry = nx, ny
            out.append((op, new))
        elif op == '':
            out.append((op, [round(a) if not isinstance(a, bytes) else a for a in args]))
        else:
            out.append((op, args))
    out = specializeCommands(out, generalizeFirst=False, maxstack=513 if cff2 else 48)
    return commandsToProgram(out)


def round_font(font):
    tag = 'CFF2' if 'CFF2' in font else 'CFF '
    top = font[tag].cff.topDictIndex[0]
    cs = top.CharStrings
    for g in cs.keys():
        c = cs[g]
        c.decompile()
        c.program = round_program(c.program, cff2=(tag == 'CFF2'))
