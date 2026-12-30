"""Healing weights with and without the ranks taught by the Ruins of Ahn'Qiraj books (Dec 29, 2026).
Greater Heal 5, Renew 10 and Prayer of Healing 5 cannot be learned yet. Run: python book_ranks.py"""
import copy
import importlib.util
from pathlib import Path

s=importlib.util.spec_from_file_location('hm',Path(__file__).parent.parent/'notes-2026-12-25-minmax/model/heal_model.py'); hm=importlib.util.module_from_spec(s); s.loader.exec_module(hm)
import inspect
def go(tag,st,books,crit_oh=None,T=300):
    keep=copy.deepcopy(hm.SPELLS)
    if not books:
        hm.SPELLS['Greater Heal']['ranks']=[r for r in keep['Greater Heal']['ranks'] if r[0]<5]
        hm.SPELLS['Renew']['ranks']=[r for r in keep['Renew']['ranks'] if r[0]<10]
        hm.SPELLS['Prayer of Healing']['ranks']=[r for r in keep['Prayer of Healing']['ranks'] if r[0]<5]
    sc=dict(hm.SC_RAID); 
    if not books: sc['inner_focus_mana']=655
    old=hm.cast.__defaults__
    if crit_oh is not None:
        d=list(old); names=list(inspect.signature(hm.cast).parameters); off=len(names)-len(d)
        d[names.index('crit_overheal')-off]=crit_oh; hm.cast.__defaults__=tuple(d)
    tal=hm.TALENTS_HOLY
    r=hm.solve(hm.derive(st,tal),tal,sc,T); w,_=hm.weights(st,tal,sc,T)
    wb,h=hm.weights(st,tal,sc,0,fn=lambda x:hm.burst_hps(hm.derive(x,tal),tal,sc))
    print(tag,T,'hps %.0f'%(r['heal']/T),r['limited'],{k:round(v,2) for k,v in w.items()},hm.fmt_mix(r['mix']),'| burst %.0f'%h,{k:round(v,2) for k,v in wb.items()})
    hm.SPELLS.clear(); hm.SPELLS.update(keep); hm.cast.__defaults__=old
if __name__=='__main__':
    S=hm.STATS_60
    for T in (120,300,480):
        go('books',S,True,T=T); go('nobooks',S,False,T=T)
    for co in (0,.25,.5,.75): go('nobooks crit waste %s'%co,S,False,co)
