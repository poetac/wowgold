import numpy as np, pandas as pd
M0,F0=47.49,0.646  # 114, median of market days Dec 11-12 (min_med)
t0=pd.Timestamp('2026-12-12')
S={'A: 14-day pace holds (M -13.8%/wk, F -10%/wk)':(-.138,-.10),'B: half that pace (M -7%/wk, F -5%/wk)':(-.07,-.05),'C: level holds after the raid drop (M -2%/wk, F 0)':(-.02,0)}
for nm,(m,f) in S.items():
    row=[nm]
    for d in ['2027-02-01','2027-04-01']:
        w=(pd.Timestamp(d)-t0).days/7
        M=M0*(1+m)**w; F=F0*(1+f)**w; p=0.95*M-2*F
        row.append(f'{d}: M {M:.1f}g, 2F {2*F:.2f}g, profit/cd {p:.1f}g, per 30 days {p*24*30/95:.0f}g')
    print(' | '.join(row))
print('today profit/cd', round(0.95*M0-2*F0,1), 'per 30d', round((0.95*M0-2*F0)*24*30/95))
