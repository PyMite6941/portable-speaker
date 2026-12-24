"""
Fit check for the case: python3 case/check_fit.py
Fails (exit 1) if parts overlap when assembled or a part is not a closed solid.
Run it after you change any size in case.py.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import case as c

body = c.make_body().translate((0, 0, c.BASE_H + c.LID_T))
lid = c.make_lid().translate((0, 0, c.BASE_H))
base = c.make_base()

problems = []
for name, a, b in [("lid vs base", lid, base), ("body vs lid", body, lid), ("body vs base", body, base)]:
    v = (a ^ b).volume()
    print(f"{name:14s} overlap {v:8.3f} mm3")
    if v > 0.01:
        problems.append(name)
for name, m in [("body", body), ("lid", lid), ("base", base)]:
    if m.status().name != "NoError" or m.genus() < 0:
        problems.append(f"{name} is not a valid solid")

if problems:
    print("FAIL:", ", ".join(problems))
    sys.exit(1)
print("OK: parts fit together")
