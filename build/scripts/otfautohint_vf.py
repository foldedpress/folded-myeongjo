# afdko otfautohint로 가변판에 힌트를 넣되, 가변판 힌트 계산의 오류 하나를 고쳐서 돌린다
# afdko 5.0.1 hinter.py calcInstanceStems: 위쪽 유령 획(isG == 'high')이면 lo를 구하지 않는데도
# 'assert lo is not None and hi is not None'로 검사해서 첫 글리프에서 멈춘다. hi만 검사하면 된다.
# 사용: python3 -I otfautohint_vf.py <otfautohint 인자...>
import sys, inspect, textwrap
import afdko.otfautohint.hinter as H
from afdko.otfautohint.__main__ import main

src = textwrap.dedent(inspect.getsource(H.dimensionHinter.calcInstanceStems))
old = """        elif isG == 'high':
            assert lo is not None and hi is not None
            lo = hi"""
new = """        elif isG == 'high':
            assert hi is not None
            lo = hi"""
assert src.count(old) == 1, 'afdko 코드가 바뀜'
ns = {}
exec(src.replace(old, new), H.__dict__, ns)
H.dimensionHinter.calcInstanceStems = ns['calcInstanceStems']
sys.exit(main(sys.argv[1:]))
